"""Exercise the same HTTPS endpoint that a driver would use."""
import io
import json
import os
from pathlib import Path
import secrets
import sys
import zipfile

from playwright.sync_api import sync_playwright


origin = f"https://{sys.argv[1]}:18284"
first = sys.argv[2] == "install"
fixture = Path(os.environ["RUNNER_TEMP"]) / "may"
initial = sys.stdin.read().strip()
if first:
    (fixture / "changed").write_text("May7!" + secrets.token_hex(16))
changed = (fixture / "changed").read_text()
receipt = b"Example Garage - Oil filter - 28.50"


def sign_in(browser, username, password):
    page = browser.new_page(base_url=origin, service_workers="block")
    page.set_default_timeout(20000)
    page.goto("/", wait_until="domcontentloaded")
    page.locator("#username").fill(username)
    page.locator("#password").fill(password)
    page.locator('button[type="submit"]').click()
    page.wait_for_url(origin + "/dashboard", wait_until="domcontentloaded")
    assert any(c["name"] == "__Host-denny-may" and c["secure"] and c["httpOnly"]
               for c in page.context.cookies())
    return page


def form_post(page, path, values, multipart=False):
    page.goto(path, wait_until="domcontentloaded")
    values["csrf_token"] = page.locator("input[name=csrf_token]").first.input_value()
    response = page.request.post(path, headers={"Referer": origin + path},
                                 **{"multipart" if multipart else "form": values})
    assert response.ok, (path, response.status)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    anon = pw.request.new_context(base_url=origin)
    assert anon.get("/health").json()["status"] == "healthy"
    for path in ("/api/v1/vehicles", "/api/ha/summary", "/api/calendar/feed"):
        assert anon.get(path).status == 401, path
    for path in ("/auth/register", "/dashboard", "/api/export/backup"):
        assert "/auth/login" in anon.get(path).url, path
    page = sign_in(browser, "admin", initial if first else changed)
    page.goto("/auth/settings", wait_until="domcontentloaded")
    assert not page.locator("#registration_enabled").is_checked()
    print("Verified HTTPS sign-in and disabled registration", sys.argv[2], flush=True)

    if first:
        token = page.request.post("/api/key/generate").json()["api_key"]
        assert token
        (fixture / "api-key").write_text(token)
    api = pw.request.new_context(base_url=origin, extra_http_headers={
        "Authorization": "Bearer " + (fixture / "api-key").read_text()
    })
    vehicles = "/api/v1/vehicles"
    if first:
        assert api.get(vehicles).json()["count"] == 0
        result = api.post(vehicles, data={"name": "Wagon", "vehicle_type": "car"})
        assert result.status == 201
        car = result.json()["id"]
        assert api.post(f"{vehicles}/{car}/fuel", data={
            "date": "2026-03-15", "odometer": 9100, "volume": 42, "total_cost": 70
        }).status == 201
        assert api.post(f"{vehicles}/{car}/expenses", data={
            "date": "2026-03-16", "category": "maintenance", "description": "Oil filter",
            "cost": 28.50, "vendor": "Example Garage"
        }).status == 201
        form_post(page, "/documents/new", {
            "vehicle_id": str(car), "title": "Service invoice", "document_type": "other",
            "file": {"name": "invoice.txt", "mimeType": "text/plain", "buffer": receipt}
        }, multipart=True)
        form_post(page, "/auth/users/create", {
            "username": "driver", "email": "driver@example.invalid",
            "password": changed, "confirm_password": changed, "role": "viewer"
        })
        form_post(page, "/auth/settings", {
            "email": "owner@example.invalid", "new_password": changed, "confirm_new_password": changed
        })

    result = api.get(vehicles).json()
    assert result["count"] == 1 and result["vehicles"][0]["name"] == "Wagon"
    car = result["vehicles"][0]["id"]
    assert api.get(f"{vehicles}/{car}/fuel").json()["total"] == 1
    assert api.get("/api/ha/summary").ok
    page.goto("/expenses/", wait_until="domcontentloaded")
    page.locator("#expense-description").fill("filter")
    page.locator("#expense-filters button").click()
    page.get_by_text("Oil filter", exact=True).wait_for()
    assert "description=filter" in page.url
    assert page.request.get(f"/vehicles/{car}/report").body().startswith(b"%PDF-")
    print("Verified fuel, expense filters, Home Assistant and PDF report", flush=True)

    with zipfile.ZipFile(io.BytesIO(page.request.get("/api/export/backup").body())) as backup:
        assert json.loads(backup.read("data.json"))["export_info"]["app_version"] == "0.51.0"
        invoice, = [name for name in backup.namelist() if name.endswith("_invoice.txt")]
        assert backup.read(invoice) == receipt
    link = "/api/" + invoice
    assert page.request.get(link).body() == receipt
    assert anon.get(link).status == 404
    driver = sign_in(browser, "driver", changed)
    assert driver.request.get(link).status == 404
    print("Verified backup including receipt and vehicle-level file access", flush=True)
    browser.close()
