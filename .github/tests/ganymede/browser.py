"""Check the real login, a playlist and HTTP range playback on an empty test host."""
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28412"
owner, admin, changed = [sys.stdin.readline().strip() for _ in range(3)]
expect.set_options(timeout=35000)


def verify(page):
    first = phase == "install"
    api = page.context.request
    assert api.get("/health").text() == "OK"
    assert api.get("/api/v1/auth/me").status in (401, 403)
    rejected = api.post("/api/v1/auth/login", data={
        "username": "admin", "password": "ganymede" if first else admin,
    })
    assert rejected.status == 400
    page.locator("#username").fill("admin")
    page.locator("#password").fill(admin if first else changed)
    with page.expect_response("**/api/v1/auth/login", timeout=60000) as login:
        page.locator('form button[type="submit"]').click()
    assert login.value.ok, login.value.status
    expect(page.get_by_role("heading", name="Recently Archived")).to_be_visible()
    user = api.get("/api/v1/auth/me").json()["data"]
    assert user["username"] == "admin" and user["role"] == "admin"
    page.goto("/playlists", wait_until="domcontentloaded")
    title = "Saturday streams"
    if first:
        page.get_by_role("button", name="Create Playlist", exact=True).click()
        page.locator('form input[required]').fill(title)
        with page.expect_response(lambda r: r.request.method == "POST" and
                                  r.url.endswith("/api/v1/playlist")) as saved:
            page.locator('form button[type="submit"]').click()
        assert saved.value.ok, saved.value.status
    expect(page.get_by_role("link", name=title)).to_be_visible()
    assert any(p["name"] == title for p in api.get("/api/v1/playlist").json()["data"])
    media = api.get("/data/videos/sample.mp4", headers={"Range": "bytes=0-63"})
    assert media.status == 206 and len(media.body()) == 64 and b"ftyp" in media.body()
    if first:
        result = api.post("/api/v1/auth/change-password", data={
            "old_password": admin, "new_password": changed, "confirm_new_password": changed,
        }, timeout=60000)
        assert result.ok, result.status
    print("Verified admin access, saved playlist and media range on", phase)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    for path in ("/", "/login", "/api/v1/playlist", "/data/videos/sample.mp4"):
        response = context.request.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Ganymede").click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    verify(page)
    browser.close()
