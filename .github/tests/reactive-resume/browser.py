"""Exercise the published web client and its same-origin API on disposable umbrelOS."""
import hashlib
import json
from pathlib import Path
import re
import sys

from playwright.sync_api import expect, sync_playwright


domain, phase, folder = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18518"
owner, password = sys.stdin.read().splitlines()
fresh = phase == "install"
record = Path(folder) / "application.json"
email = "casey@example.test"
title = "Product Designer"
company = "Northwind Studio"


def checked(response):
    assert response.ok, (response.url, response.status)
    return response.json()


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 940})
    api = context.request
    anonymous = pw.request.new_context(base_url=origin)
    for route in ["/", "/api/health", "/api/openapi/resumes", "/api/auth/get-session", "/mcp"]:
        assert anonymous.get(route, max_redirects=0).status in (302, 303, 307, 308, 401, 403), route
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/api/health").ok
    flags = checked(api.get("/api/openapi/flags"))
    assert flags["appUrl"] == origin and flags["disableSignups"] == (not fresh)
    assert not (flags["allowGuestLogin"] or flags["disableEmailAuth"] or flags["smtpEnabled"])
    assert api.get("/api/openapi/resumes").status == 401
    print("Verified HTTPS, Umbrel access control and registration settings after", phase)

    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/auth/register" if fresh else "/auth/login", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && !!crypto.randomUUID")
    if fresh:
        page.get_by_role("textbox", name="Name", exact=True).fill("Casey Fisher")
        page.get_by_label("Email address", exact=True).fill(email)
    else:
        page.get_by_label("Email or username", exact=True).fill(email)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name="Create account" if fresh else "Sign in", exact=True).click()
    page.wait_for_url(re.compile(r"/dashboard"))
    print("Signed in through the browser after", phase)

    if fresh:
        resume = checked(api.post("/api/openapi/resumes", data={"name": title, "tags": []}))
        cv = checked(api.get(f"/api/openapi/resumes/{resume}"))["data"]
        cv["basics"]["name"] = "Casey Fisher"
        cv["summary"]["content"] = "<p>I design accessible tools for teachers.</p>"
        update = api.put(f"/api/openapi/resumes/{resume}", data={"data": cv})
        assert update.ok, update.status
        letter = checked(api.post("/api/openapi/cover-letters", data={
            "name": "Design role", "resumeId": resume, "content": "<p>I would like to join your team.</p>"
        }))["id"]
        job = checked(api.post("/api/openapi/applications", data={
            "company": company, "role": title, "resumeId": resume, "coverLetterId": letter
        }))
        print("Created resume, cover letter and application")
        page.goto(f"/builder/{resume}", wait_until="domcontentloaded")
        with page.expect_download(timeout=90000) as event:
            page.get_by_role("button", name="Download PDF", exact=True).click()
        pdf = event.value.path().read_bytes()
        assert pdf.startswith(b"%PDF-") and len(pdf) > 1024
        uploaded = checked(api.post("/api/openapi/files", multipart={
            "file": {"name": "application.pdf", "mimeType": "application/pdf", "buffer": pdf}
        }))
        url = uploaded["url"]
        assert url.startswith(origin + "/api/uploads/")
        digest = hashlib.sha256(pdf).hexdigest()
        record.write_text(json.dumps([resume, letter, job, url, digest]))
        print("Downloaded a PDF from the editor and saved it as a private upload")
    else:
        resume, letter, job, url, digest = json.loads(record.read_text())
        page.goto(f"/builder/{resume}", wait_until="domcontentloaded")
        expect(page.get_by_role("button", name="Download PDF", exact=True)).to_be_visible(timeout=45000)

    saved = checked(api.get(f"/api/openapi/resumes/{resume}"))
    assert saved["data"]["basics"]["name"] == "Casey Fisher" and not saved["isPublic"]
    assert checked(api.get(f"/api/openapi/cover-letters/{letter}"))["sourceResumeId"] == resume
    vacancy = checked(api.get(f"/api/openapi/applications/{job}"))
    assert vacancy["company"] == company and vacancy["resumeId"] == resume and vacancy["coverLetterId"] == letter
    assert anonymous.get(url, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    result = api.get(url)
    assert result.ok and hashlib.sha256(result.body()).hexdigest() == digest
    anonymous.dispose()
    browser.close()
    print("Verified linked documents, private file contents and saved edits after", phase)
