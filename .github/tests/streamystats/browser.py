"""Check the first connection and a fresh login after an Umbrel restart."""
import sys
import time

from playwright.sync_api import Error, expect, sync_playwright

domain, phase, host = sys.argv[1:]
owner, admin = (sys.stdin.readline().strip() for _ in range(2))
base = f"https://{domain}"
origin = base + ":28431"
auth = 'MediaBrowser Client="CI", Device="Browser", DeviceId="stats-test", Version="1.0"'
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
    response = api.post("/Auth/Keys?app=Streamystats", headers=headers)
    assert response.ok, response.status
    keys = api.get("/Auth/Keys", headers=headers).json()["Items"]
    key = next(x["AccessToken"] for x in keys if x["AppName"] == "Streamystats")
    api.dispose()
    return key


with sync_playwright() as pw:
    if phase == "install":
        key = seed(pw, 8096)
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ("/", "/setup", "/servers/1/dashboard", "/api/health"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Streamystats", exact=True).click()
    if phase == "install":
        page.wait_for_url(origin + "/setup")
        page.locator("input[name=url]").fill(f"http://{domain}:8096")
        page.locator("input[name=apikey]").fill(key)
        page.get_by_role("button", name="Create", exact=True).click()
    page.wait_for_url(origin + "/servers/1/login")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("input[name=username]").fill("owner")
    page.locator("input[name=password]").fill(admin)
    page.get_by_role("button", name="Sign In", exact=True).click()
    page.wait_for_url(origin + "/servers/1/dashboard")
    expect(page.get_by_role("heading", name="Home", exact=True)).to_be_visible()
    for name in ("streamystats-session", "streamystats-token"):
        assert any(c["name"] == name and c["httpOnly"] and c["secure"] for c in context.cookies()), name
    page.goto("/servers/1/dashboard/clients", wait_until="domcontentloaded")
    expect(page.get_by_role("heading", name="Client Statistics", exact=True)).to_be_visible()
    assert api.get("/api/health").json()["status"] == "ok"
    print(phase, "Umbrel authentication, Jellyfin sign-in and client statistics verified")
    browser.close()
