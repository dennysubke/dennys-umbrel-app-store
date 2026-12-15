"""Exercise the installed app through the real Umbrel HTTPS proxy."""
import os
import re
import secrets
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

origin = f"https://{sys.argv[1]}:1349"
first = sys.argv[2] == "install"
initial = sys.stdin.read().strip()
fixture = Path(os.environ["RUNNER_TEMP"]) / "snapotter"
views = fixture / "views"
views.mkdir(exist_ok=True)
password_file = fixture / "changed"
if first:
    password_file.write_text("Otter-1!" + secrets.token_hex(14))
password = password_file.read_text()
photo = fixture.parent / "coast.jpg"
expect.set_options(timeout=30000)


def upload(page):
    with page.expect_file_chooser() as picker:
        page.get_by_role("button", name=re.compile("upload from computer", re.I)).first.click()
    picker.value.set_files(photo)


def capture(page, name):
    page.evaluate("document.fonts.ready")
    page.mouse.move(1, 1)
    page.wait_for_timeout(650)
    page.screenshot(path=views / (name + ".png"), animations="disabled")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    page = browser.new_page(base_url=origin, viewport={"width": 1240, "height": 610},
                            device_scale_factor=1.5, locale="en-US", color_scheme="light")
    api = pw.request.new_context(base_url=origin)
    anonymous = pw.request.new_context(base_url=origin)
    assert api.get("/api/v1/health").json()["version"] == "2.4.0"
    assert api.get("/api/v1/readyz").ok
    assert api.get("/api/v1/config/auth").json()["authEnabled"] is True
    assert api.get("/api/v1/config/analytics").json()["enabled"] is False
    assert api.get("/api/v1/files").status == 401
    print("Verified HTTPS, authentication requirement and disabled analytics")
    if first:
        res = api.post("/api/auth/login", data={"username": "admin", "password": initial})
        assert res.ok and res.json()["user"]["mustChangePassword"] is True, res.status
        temporary = {"Authorization": "Bearer " + res.json()["token"]}
        assert api.get("/api/v1/files", headers=temporary).status == 403
        assert api.post("/api/auth/change-password", headers=temporary, data={
            "currentPassword": initial, "newPassword": password}).ok
    assert api.post("/api/auth/login", data={"username": "admin", "password": initial}).status == 401

    page.goto("/login")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(password)
    page.locator("button[type=submit]").click()
    expect(page.locator("[data-search-input]")).to_have_attribute("placeholder", re.compile("[1-9]"))
    headers = {"Authorization": "Bearer " + page.evaluate("localStorage.getItem('snapotter-token')")}
    assert api.get("/api/v1/admin/health", headers=headers).json()["database"] == "ok"
    assert any(c["name"] == "snapotter-session" and c["secure"] and c["httpOnly"]
               for c in page.context.cookies())
    print("Verified browser login with changed password and secure session cookie")
    file_id = fixture / "file-id"
    if first:
        capture(page, "tools")
        result = api.post("/api/v1/files/upload", headers=headers, multipart={
            "file": {"name": photo.name, "mimeType": "image/jpeg", "buffer": photo.read_bytes()}})
        assert result.ok, (result.status, result.text()[:180])
        file_id.write_text(result.json()["files"][0]["id"])
    path = "/api/v1/files/" + file_id.read_text() + "/download"
    assert anonymous.get(path).status == 401
    assert api.get(path, headers=headers).body() == photo.read_bytes()
    print("Verified private library file byte for byte", sys.argv[2])

    if first:
        page.goto("/image/compress")
        upload(page)
        page.locator("#compress-target-size").fill("72")
        page.get_by_test_id("compress-submit").click()
        slider = page.get_by_role("slider", name="Before/after comparison slider")
        expect(slider).to_be_visible()
        images = slider.locator("img")
        expect(images).to_have_count(2)
        page.wait_for_function("""() => [...document.querySelectorAll('[role=slider] img')]
            .filter(img => img.complete && img.naturalWidth > 0).length >= 2""")
        assert images.nth(0).get_attribute("src") != images.nth(1).get_attribute("src")
        capture(page, "compression")
        size = images.nth(1).evaluate("""async img => {
            const response = await fetch(img.currentSrc)
            if (!response.ok || !img.naturalWidth) return 0
            return (await response.blob()).size
        }""")
        assert 0 < size <= 72000 < photo.stat().st_size, size
        print("Verified compression from", photo.stat().st_size, "to", size, "bytes and result preview")

        page.set_viewport_size({"width": 1270, "height": 720})
        page.goto("/automate")
        page.get_by_role("button", name=re.compile("Resize", re.I)).first.click()
        page.locator("#resize-width").fill("800")
        page.get_by_role("button", name=re.compile("Compress", re.I)).first.click()
        page.get_by_role("button", name="Quality", exact=True).click()
        page.get_by_role("button", name=re.compile("Convert", re.I)).first.click()
        page.locator("#convert-target-format").select_option("webp")
        upload(page)
        expect(page.get_by_text("coast.jpg", exact=True).first).to_be_visible()
        expect(page.get_by_text(re.compile("3 steps configured", re.I))).to_be_visible()
        capture(page, "pipeline")
        page.get_by_role("button", name="Save", exact=True).click()
        page.get_by_placeholder("Pipeline name").fill("Coastal photos")
        page.get_by_role("button", name="Save", exact=True).click()
        expect(page.get_by_placeholder("Pipeline name")).not_to_be_visible()
        page.get_by_role("button", name="Process", exact=True).click()
        expect(page.get_by_role("slider", name="Before/after comparison slider")).to_be_visible(timeout=60000)
        print("Saved and ran a three-step photo pipeline")
    pipelines = api.get("/api/v1/pipeline/list", headers=headers).json()["pipelines"]
    assert any(p["name"] == "Coastal photos" for p in pipelines)
    print("Verified saved pipeline", sys.argv[2])
    api.dispose()
    anonymous.dispose()
    browser.close()
