"""Test a clean browser on a disposable Umbrel host before and after restart."""
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
owner, initial, changed = sys.stdin.read().splitlines()
first = phase == "install"
dashboard = f"https://{domain}"
origin = dashboard + ":7889"
expect.set_options(timeout=30000)


def verify(page):
    api = page.context.request
    assert api.get("/status").json()["status"] == "healthy"
    assert api.get("/api/v1/settings/").status == 401
    page.locator("#username").fill("admin")
    page.locator("#password").fill(initial if first else changed)
    with page.expect_response(lambda r: r.url.endswith("/api/v1/auth/login")) as login:
        page.get_by_role("button", name="Sign In", exact=True).click()
    assert login.value.ok
    expect(page.get_by_role("heading", name="Welcome to Trailarr")).to_be_visible()
    setup = api.get("/api/v1/setup/status").json()
    assert setup["needed"] and not setup["downloads_enabled"]
    settings = api.get("/api/v1/settings/").json()
    assert settings["version"].lstrip("v") == "0.15.1"
    assert not settings["delete_corrupted_trailers"] and not settings["webui_disable_auth"]
    assert not settings["update_ytdlp"]
    profiles = api.get("/api/v1/trailerprofiles/").json()
    assert {p["for_movies"] for p in profiles if p["enabled"]} == {True, False}
    for path in ("/downloads/movies", "/downloads/shows"):
        folders = api.get("/api/v1/files/files_simple", params={"path": path}).json()
        assert any(f["name"] == "Example" for f in folders), path
    page.get_by_role("button", name="Continue", exact=True).click()
    expect(page.get_by_role("heading", name="Connect your library")).to_be_visible()
    if first:
        change = api.put("/api/v1/settings/updatelogin", data={
            "current_password": initial, "new_username": None, "new_password": changed,
        })
        assert change.ok and "successfully" in change.json()
    print(phase, "Trailarr sign-in, preview, profiles, folders and setup guide passed")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    for path in ("/", "/status", "/api/v1/settings/", "/api/v1/auth/status", "/settings/profiles"):
        response = context.request.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert context.request.post(dashboard + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": dashboard}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Trailarr").click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    verify(page)
    browser.close()
