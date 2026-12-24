"""Check the first connection and a fresh login after an Umbrel restart."""
import re
import sys
import time
from urllib.parse import urlparse

from playwright.sync_api import Error, expect, sync_playwright

domain, phase, host = sys.argv[1:]
owner, admin = (sys.stdin.readline().strip() for _ in range(2))
base = f"https://{domain}"
origin = base + ":6246"
auth = 'MediaBrowser Client="CI", Device="Browser", DeviceId="maintainerr-test", Version="1.0"'
expect.set_options(timeout=30000)


def seed(pw, port):
    # Only called once on the isolated test network, before linking the server.
    api = pw.request.new_context(base_url=f"http://{host}:{port}", extra_http_headers={"Authorization": auth})
    for _ in range(90):
        try:
            if api.get("/Startup/User", timeout=3000).ok:
                break
        except Error:
            pass
        time.sleep(2)
    else:
        raise RuntimeError(f"Jellyfin on port {port} did not start")
    assert api.post("/Startup/User", data={"Name": "owner", "Password": admin}).ok
    assert api.post("/Startup/Configuration", data={
        "ServerName": f"Source {port}", "UICulture": "en-US",
        "MetadataCountryCode": "US", "PreferredMetadataLanguage": "en",
    }).ok
    assert api.post("/Startup/RemoteAccess", data={"EnableRemoteAccess": True, "EnableAutomaticPortMapping": False}).ok
    assert api.post("/Startup/Complete").ok
    token = api.post("/Users/AuthenticateByName", data={"Username": "owner", "Pw": admin}).json()["AccessToken"]
    headers = {"Authorization": f'{auth}, Token="{token}"'}
    options = {
        "Enabled": True, "EnableRealtimeMonitor": False, "EnableInternetProviders": False,
        "TypeOptions": [{"Type": "Movie", "MetadataFetchers": [], "ImageFetchers": [], "ImageOptions": []}],
        "PathInfos": [{"Path": "/media"}],
    }
    assert api.post("/Library/VirtualFolders?name=Movies&collectionType=movies&refreshLibrary=true",
                    headers=headers, data={"LibraryOptions": options}).ok
    # Startup can still be scanning the empty library when the folder is added.
    for attempt in range(60):
        if attempt in (3, 12, 30):
            assert api.post("/Library/Refresh", headers=headers).ok
        films = api.get("/Items?recursive=true&IncludeItemTypes=Movie", headers=headers).json()["Items"]
        if len(films) == 1:
            break
        time.sleep(1)
    else:
        raise RuntimeError(f"No test movie found on port {port}")
    response = api.post("/Auth/Keys?app=Maintainerr", headers=headers)
    assert response.ok, response.status
    keys = api.get("/Auth/Keys", headers=headers).json()["Items"]
    key = next(x["AccessToken"] for x in keys if x["AppName"] == "Maintainerr")
    api.dispose()
    return key


with sync_playwright() as pw:
    if phase == "install":
        key = seed(pw, 8096)
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda route: route.continue_() if urlparse(route.request.url).hostname == domain else route.abort())
    api = context.request
    for path in ("/", "/rules", "/api/health/ready", "/api/settings/jellyfin", "/api/rules", "/api/swagger"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Maintainerr", exact=True).click()
    page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    assert api.get("/api/health/ready").json()["database"] == "ok"
    assert api.get("/api/settings/version").text().strip() == "3.34.0"
    assert api.get("/api/settings/telemetry/status").json()["forcedOff"]
    assert api.get("/api/rules").json() == []
    server = f"http://{domain}:8096"
    if phase == "install":
        expect(page.get_by_text("Welcome to Maintainerr!", exact=True)).to_be_visible()
        page.get_by_role("button", name=re.compile("get started", re.I)).click()
        for name in ("Plex", "Emby", "Jellyfin"):
            expect(page.get_by_role("button", name=re.compile(name))).to_be_visible()
        page.get_by_role("button", name=re.compile("Jellyfin")).click()
        form = page.locator("form").filter(has=page.locator('input[name="jellyfin_url"]'))
        # The inputs render before the saved settings arrive. That first
        # response resets both fields, even on a brand new installation.
        save_button = form.get_by_role("button", name="Save Changes")
        expect(save_button).to_be_enabled()
        form.locator('input[name="jellyfin_url"]').fill(server)
        form.locator('input[name="jellyfin_api_key"]').fill(key)
        expect(form.locator('input[name="jellyfin_url"]')).to_have_value(server)
        with page.expect_response(lambda r: r.url.endswith("/api/settings/jellyfin/test")) as connection:
            form.get_by_role("button", name="Test Connection").click()
        assert connection.value.ok and connection.value.json()["code"] == 1, "Jellyfin connection failed"
        expect(form.locator('select[name="jellyfin_user_id"]')).to_be_enabled()
        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/api/settings/jellyfin")) as save:
            save_button.click()
        assert save.value.ok and save.value.json()["code"] == 1
    settings = api.get("/api/settings").json()
    assert settings["media_server_type"] == "jellyfin" and settings["jellyfin_url"] == server
    assert settings["jellyfin_user_id"]
    movies = api.get("/api/media-server/libraries").json()
    assert any(item["title"] == "Movies" and item["type"] == "movie" for item in movies)
    page.goto("/rules", wait_until="domcontentloaded")
    page.get_by_text("New Rule", exact=True).click()
    # The rules list also has an element with id="library" while the
    # editor loads. Select the field in the new rule, not the list filter.
    page.wait_for_url(origin + "/rules/new")
    library = page.locator('select[name="libraryId"]')
    library.select_option(label="Movies")
    expect(library.locator("option:checked")).to_have_text("Movies")
    # Check the documented non-deleting action on an unsaved draft only.
    action = page.locator("#Radarr-action")
    action.select_option(label="Do nothing")
    expect(action.locator("option:checked")).to_have_text("Do nothing")
    assert api.get("/api/rules").json() == []
    print(phase, "Umbrel authentication, SQLite, Jellyfin and the Do nothing action verified")
    browser.close()
