"""Use the real first-run wizard without third-party metadata credentials."""
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:5198"
owner, admin = [sys.stdin.readline().strip() for _ in range(2)]
email = "player@example.test"
expect.set_options(timeout=35000)


def check_access(context):
    api = context.request
    for path in ("/", "/api/v1.1/System/Version", "/api/v1.1/Library", "/api/v1.1/FirstSetup/0"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok


def setup(page):
    page.locator("#first_welcome button").click()
    page.locator("#login_email").fill(email)
    page.locator("#login_password").fill(admin)
    page.locator("#login_confirmpassword").fill(admin)
    with page.expect_response("**/api/v1.1/FirstSetup/0") as create:
        page.locator("#login_createaccount").click()
    assert create.value.ok
    page.locator("#login_signatures_localonly").check()
    page.locator("#wizard-next").click()
    page.locator("#login_metadata_none").check()
    with page.expect_response("**/api/v1.1/FirstSetup/1") as settings:
        page.locator("#wizard-next").click()
    assert settings.value.ok
    expect(page.locator("#banner_library")).to_be_visible()


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block",
                                  viewport={"width": 1490, "height": 920})
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    check_access(context)
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Gaseous Server", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    api = context.request
    version = api.get("/api/v1.1/System/Version").json()
    assert version["AppVersion"].startswith("2.0.0") and int(version["DBSchemaVersion"]) >= 1044
    assert api.get("/api/v1.1/HealthCheck").ok
    assert api.get("/api/v1.1/Library", max_redirects=0).status in (401, 403, 302)
    print(phase, "verified HTTPS, Umbrel login and Gaseous access controls")
    if phase == "install":
        assert str(version["FirstRunStatus"]) == "0"
        setup(page)
        library = api.post("/api/v1.1/Library?Name=Harbour&DefaultPlatformId=18&Path=%2Froms")
        assert library.ok, library.status
        assert api.get("/api/v1.1/BackgroundTasks/LibraryScan?ForceRun=true").ok
    else:
        assert str(version["FirstRunStatus"]) == "2"
        assert api.post("/api/v1.1/Account/Login", data={"email": email, "password": admin, "rememberMe": True}).ok
    assert api.get("/api/v1.1/Account/Profile/Basic").ok
    libraries = api.get("/api/v1.1/Library").json()
    assert any(item["isDefaultLibrary"] for item in libraries)
    assert any(item["name"] == "Harbour" and item["path"].rstrip("/") == "/roms" for item in libraries)
    page.goto("/index.html?page=library", wait_until="domcontentloaded")
    expect(page.locator("#games_filter_panel")).to_be_attached()
    expect(page.locator("#banner_upload")).to_be_visible()
    loader = api.get("/emulators/EmulatorJS/data/loader.js")
    assert loader.ok and "EJS_" in loader.text()
    print(phase, "verified administrator, library, ROM folder and bundled emulator loader")
    browser.close()
