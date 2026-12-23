"""Check Piwigo end to end using only the disposable umbrelOS fixture."""

import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

domain, phase, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18961"
owner, initial, changed = [sys.stdin.readline().strip() for _ in range(3)]


def enter(page, api):
    for path in ("/", "/identification.php", "/admin.php", "/ws.php?format=json", "/i.php"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Piwigo", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin


def verify(page, api):
    def call(method, image=None, **data):
        fields = {"method": "pwg." + method, **data}
        if image:
            fields["image"] = {"name": "sample.png", "mimeType": "image/png", "buffer": image}
            response = api.post("/ws.php?format=json", multipart=fields)
        else:
            response = api.post("/ws.php?format=json", form=fields)
        assert response.ok, (method, response.status)
        result = response.json()
        assert result["stat"] == "ok", (method, result.get("err"))
        return result["result"]

    assert api.get("/install.php").status == 404
    assert api.get("/local/config/database.inc.php").status == 404
    page.goto("/identification.php")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(initial if phase == "install" else changed)
    page.locator('input[name="login"]').click()
    page.wait_for_load_state("domcontentloaded")
    info = call("session.getStatus")
    assert info["username"] == "admin" and info["status"] == "webmaster"
    assert info["version"] == "16.5.0"
    session = next(c for c in page.context.cookies() if c["name"] == "denny_piwigo_session")
    assert session["secure"] and session["httpOnly"]
    print(phase, "verified sign-in to Piwigo", info["version"])
    assert page.goto("/admin.php").ok
    assert page.locator('a[href*="photos_add"]').count() > 0

    def album(name):
        return next(a for a in call("categories.getList", recursive="true")["categories"] if a["name"] == name)

    def verify_image(name, expected):
        item = album(name)
        assert item["status"] == "private"
        photo, = call("categories.getImages", cat_id=str(item["id"]))["images"]
        for url in (photo["element_url"], photo["derivatives"]["thumb"]["url"]):
            assert url.startswith(origin + "/"), "Piwigo lost the public HTTPS host or port"
            result = api.get(url)
            assert result.ok and result.headers["content-type"].startswith("image/") and len(result.body()) > 100
            if expected and url == photo["element_url"]:
                assert result.body() == expected
        print(phase, "verified original and thumbnail in", name)

    upload = (Path(fixture) / "upload.png").read_bytes()
    if phase == "install":
        item = call("categories.add", name="Weekends")
        call("images.addSimple", image=upload, name="Sample", category=str(item["id"]), tags="Hiking")
        call("images.emptyLounge")
    verify_image("Weekends", upload)
    if phase == "install":
        call("users.setMyInfo", pwg_token=info["pwg_token"], password=initial, new_password=changed,
             conf_new_password=changed, email="owner@example.invalid")
        print("Updated the administrator profile")
    else:
        response = api.post("/admin.php?page=site_update&site=1", form={
            "submit": "Synchronize", "sync": "files", "sync_meta": "1",
            "privacy_level": "0", "subcats-included": "1"
        })
        assert response.ok
        verify_image("Trip", None)
        assert api.get("/galleries/Library/Trip/sample.jpg").status == 404
        print("Confirmed the new password, upload persistence and folder synchronization")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", timezone_id="Europe/Berlin")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    enter(page, context.request)
    verify(page, context.request)
    browser.close()
