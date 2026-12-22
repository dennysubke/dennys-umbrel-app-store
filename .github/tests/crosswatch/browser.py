"""Exercise the setup wizard and save a local movie without third-party credentials."""
import re
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28411"
owner, admin = [sys.stdin.readline().strip() for _ in range(2)]
expect.set_options(timeout=35000)


def check_receivers(api):
    for provider in ("plex", "jellyfin", "emby"):
        response = api.post(f"/webhook/{provider}?profile=invalid", data={}, max_redirects=0)
        assert response.ok and response.json()["ignored"], provider
    response = api.post("/webhook/plexwatcher?token=invalid", data={}, max_redirects=0)
    assert response.status == 401 and response.json()["detail"] == "invalid_webhook_token"
    print("Inactive receivers ignored playback and Plex ratings rejected a bad token")


def verify(page):
    api = page.context.request
    first = phase == "install"
    assert api.get("/healthz").json()["ok"]
    assert api.get("/api/config").status == (403 if first else 401)
    if first:
        page.get_by_role("button", name=re.compile("Set up sign-in")).click()
        page.locator("#sw-auth-user").fill("cinema")
        page.locator("#sw-auth-pass").fill(admin)
        page.locator("#sw-auth-pass2").fill(admin)
        with page.expect_response("**/api/app-auth/credentials") as saved:
            page.locator('button.sw-action[data-x="save"]').click()
        assert saved.value.ok, saved.value.status
        expect(page.locator("#sw-auth-user")).to_be_hidden()
    else:
        page.locator("#login-form #u").fill("cinema")
        page.locator("#login-form #p").fill(admin)
        with page.expect_response("**/api/app-auth/login") as saved:
            page.locator("#login-form #go").click()
        assert saved.value.ok, saved.value.status
    expect(page.locator("#tab-main")).to_be_visible()
    status = api.get("/api/app-auth/status").json()
    assert status["authenticated"] and status["is_admin"] and status["username"] == "cinema"
    session = next(c for c in page.context.cookies(origin) if c["name"] == "cw_auth")
    assert session["httpOnly"] and session["secure"]
    config = api.get("/api/config").json()
    assert config["version"] == "0.17.0" and "plex" in config and "jellyfin" in config
    assert api.get("/api/health/database").json()["file_bytes"] > 0
    assert api.get("/api/pairs").json() == []
    path = "/api/profile/shelf/movie/603"
    if first:
        movie = {"title": "The Matrix", "year": 1999, "copies": [{"format": "dvd", "shelf": "Cinema"}]}
        result = api.put(path, data=movie, headers={"Origin": origin})
        assert result.ok and result.json()["ok"], result.status
    entry = api.get(path).json()["entry"]
    assert entry["title"] == "The Matrix" and entry["year"] == 1999
    assert entry["copies"][0]["shelf"] == "Cinema"
    page.locator("#tab-main").click()
    expect(page.get_by_role("heading", name="Sync Hub", exact=True)).to_be_visible()
    expect(page.locator("#run")).to_be_visible()
    print("Verified local login, Sync Hub, database and saved DVD on", phase)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    for path in ("/", "/login", "/api/app-auth/credentials", "/api/webhooks/urls", "/api/config", "/api/pairs"):
        response = context.request.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    check_receivers(context.request)
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open CrossWatch").click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    verify(page)
    browser.close()
