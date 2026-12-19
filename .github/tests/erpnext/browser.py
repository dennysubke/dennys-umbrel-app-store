"""Use the published HTTPS endpoint on a disposable Umbrel for the full check."""
import json
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright


domain, phase, folder = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18519"
owner, admin = sys.stdin.read().splitlines()
company = "Harbor Works"
record = Path(folder) / "record.json"


def checked(response):
    if not response.ok:
        print("Request failed", response.status, response.url.split("?")[0])
        if "application/json" in response.headers.get("content-type", ""):
            print("Frappe exception type", response.json().get("exc_type"))
        raise AssertionError("Unexpected HTTP response")
    return response.json()


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 940})
    api = context.request
    anonymous = pw.request.new_context(base_url=origin)
    for route in ["/", "/login", "/api/method/ping", "/files/probe.txt", "/socket.io/?EIO=4&transport=polling"]:
        assert anonymous.get(route, max_redirects=0).status in (302, 303, 307, 308, 401, 403), route
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert checked(api.get("/api/method/ping"))["message"] == "pong"
    print("Verified HTTPS and Umbrel authentication after", phase)
    page = context.new_page()
    page.set_default_timeout(60000)
    page.goto("/login", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext")
    assert page.locator('input[type="password"]').count() >= 1
    checked(api.post("/api/method/login", form={"usr": "Administrator", "pwd": admin}, headers={"Origin": origin}))
    assert checked(api.get("/api/method/frappe.auth.get_logged_user"))["message"] == "Administrator"
    print("Signed in as Administrator")
    page.goto("/desk", wait_until="domcontentloaded")
    page.wait_for_function("() => window.frappe && frappe.csrf_token && frappe.boot && frappe.boot.sitename")
    assert page.evaluate("frappe.boot.sitename") == "erpnext.localhost"
    headers = {"X-Frappe-CSRF-Token": page.evaluate("frappe.csrf_token"), "Origin": origin}
    if phase == "install":
        year = date.today().year
        setup = dict(country="Germany", language="English", timezone="Europe/Berlin",
                     currency="EUR", company_name=company, company_abbr="HW",
                     chart_of_accounts="Standard", fy_start_date=f"{year}-01-01",
                     fy_end_date=f"{year}-12-31", domain="Manufacturing")
        result = checked(api.post("/api/method/frappe.desk.page.setup_wizard.setup_wizard.setup_complete",
                                  form={"args": json.dumps(setup)}, headers=headers, timeout=180000))
        assert result.get("message", {}).get("status") == "ok", result.get("exc_type")
        print("Completed the setup wizard")
        project = checked(api.post("/api/resource/Project", data={"project_name": "Warehouse shelving",
                               "company": company}, headers=headers))["data"]["name"]
        upload = checked(api.post("/api/method/upload_file", headers=headers, multipart={
            "doctype": "Project", "docname": project, "is_private": "1",
            "file": {"name": "shelving.txt", "mimeType": "text/plain", "buffer": b"Six shelves"}
        }))["message"]["file_url"]
        assert upload.startswith("/private/files/")
        record.write_text(json.dumps([project, upload]))
    project, upload = json.loads(record.read_text())
    assert checked(api.get("/api/resource/Company/" + quote(company)))["data"]["default_currency"] == "EUR"
    assert checked(api.get("/api/resource/Project/" + quote(project)))["data"]["project_name"] == "Warehouse shelving"
    assert api.get(upload).body() == b"Six shelves"
    assert anonymous.get(upload, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    print("Verified company, project and private attachment after", phase)
    pdf = api.get("/api/method/frappe.utils.print_format.download_pdf",
                  params={"doctype": "Project", "name": project, "format": "Standard", "no_letterhead": "1"},
                  timeout=120000)
    assert pdf.ok and pdf.body().startswith(b"%PDF-"), pdf.status
    print("Verified project PDF after", phase)
    page.goto("/desk/project/" + quote(project), wait_until="domcontentloaded")
    page.wait_for_function("() => window.frappe?.realtime?.socket?.connected === true")
    print("Verified authenticated Socket.IO connection after", phase)
    browser.close()
