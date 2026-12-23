"""Use only synthetic records on disposable umbrelOS hosts."""

import sys
from io import BytesIO
from urllib.parse import urlparse
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28427"
owner, initial, changed = [sys.stdin.readline().strip() for _ in range(3)]
attachment = b"Fictional lab attachment for the MediKeep installation test."
expect.set_options(timeout=35000)


def enter(page, api):
    for path in ("/", "/health", "/api/v1/auth/registration-status", "/api/v1/patients/me"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open MediKeep", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin


def verify(page, api):
    def get(path):
        result = api.get("/api/v1/" + path)
        assert result.ok, (path, result.status)
        return result.json()

    assert api.get("/health").json()["version"] == "0.76.1"
    assert get("auth/registration-status")["registration_enabled"] is False
    assert api.get("/api/v1/patients/me").status == 401
    page.locator("#username").fill("admin")
    page.locator("#password").fill(initial if phase == "install" else changed)
    page.get_by_role("button", name="Sign In", exact=True).click()
    if phase == "install":
        page.wait_for_url("**/change-password")
        page.locator("#currentPassword").fill(initial)
        page.locator("#newPassword").fill(changed)
        page.locator("#confirmPassword").fill(changed)
        page.get_by_role("button", name="Set New Password", exact=True).click()
    page.wait_for_url("**/dashboard")
    expect(page.get_by_text("Patient Information", exact=True).first).to_be_visible()
    assert any(c["name"] == "medapp_session" and c["secure"] and c["httpOnly"]
               for c in page.context.cookies())
    print(phase, "verified sign-in, secure session and disabled self-registration")
    patient = get("patients/me")["id"]
    if phase == "install":
        result = api.post("/api/v1/medications/", data={
            "patient_id": patient, "medication_name": "Demo supplement", "status": "active",
        })
        assert result.ok, result.status
        lab = api.post("/api/v1/lab-results/", data={
            "patient_id": patient, "test_name": "Demo panel", "status": "completed",
        })
        assert lab.ok, lab.status
        upload = api.post(f"/api/v1/lab-results/{lab.json()['id']}/files", multipart={
            "file": {"name": "sample.txt", "mimeType": "text/plain", "buffer": attachment},
        })
        assert upload.ok, upload.status
        reading = api.post("/api/v1/vitals/", data={
            "patient_id": patient, "recorded_date": "2026-01-02T10:00:00Z", "heart_rate": 76,
        })
        assert reading.ok, reading.status
        backup = api.post("/api/v1/admin/backups/create-full", data={"description": "Smoke test"}, timeout=90000)
        assert backup.ok, backup.status

    med, = get("medications/")
    assert med["patient_id"] == patient and med["medication_name"] == "Demo supplement"
    lab, = get("lab-results/")
    assert lab["test_name"] == "Demo panel"
    doc, = get(f"lab-results/{lab['id']}/files")
    assert api.get(f"/api/v1/lab-result-files/{doc['id']}/download").body() == attachment
    pdf = api.post("/api/v1/custom-reports/generate", data={
        "selected_records": [{"category": "medications", "record_ids": [med["id"]]}],
    }, timeout=60000)
    assert pdf.ok and pdf.body().startswith(b"%PDF-"), pdf.status
    saved, = get("admin/backups/")["backups"]
    archive = api.get(f"/api/v1/admin/backups/{saved['id']}/download")
    assert archive.ok, archive.status
    with ZipFile(BytesIO(archive.body())) as bundle:
        assert bundle.testzip() is None
        assert bundle.read("database.dump").startswith(b"PGDMP")
        assert any(bundle.read(n) == attachment for n in bundle.namelist() if n.startswith("uploads/"))
    page.goto("/medications")
    expect(page.get_by_text("Demo supplement", exact=True).first).to_be_visible()
    page.set_viewport_size({"width": 393, "height": 852})
    page.goto("/vitals")
    table = page.locator("table").first
    expect(table.locator("tbody")).to_contain_text("76")
    table.scroll_into_view_if_needed()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert table.evaluate("""table => {
        const panel = table.parentElement
        panel.scrollLeft = panel.scrollWidth
        return panel.scrollLeft > 0 && panel.getBoundingClientRect().right <= innerWidth
    }""")
    print(phase, "verified records, mobile table scrolling, attachment, PDF and backup contents")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", timezone_id="Europe/Berlin")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    enter(page, context.request)
    verify(page, context.request)
    browser.close()
