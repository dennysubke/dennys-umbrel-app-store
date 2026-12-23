"""Install, connect and stream through a disposable Umbrel HTTPS gateway."""
import secrets
import sys
import time

from playwright.sync_api import Error, expect, sync_playwright

domain, phase, host = sys.argv[1:]
owner, admin, viewer = (sys.stdin.readline().strip() for _ in range(3))
base = f"https://{domain}"
origin = base + ":28430"
sources = (8096, 8097)
auth = 'MediaBrowser Client="CI", Device="Browser", DeviceId="js-test", Version="1.0"'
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
    password = secrets.token_hex(20)
    assert api.post("/Startup/User", data={"Name": "owner", "Password": password}).ok
    assert api.post("/Startup/Configuration", data={
        "ServerName": f"Source {port}", "UICulture": "en-US",
        "MetadataCountryCode": "US", "PreferredMetadataLanguage": "en",
    }).ok
    assert api.post("/Startup/RemoteAccess", data={"EnableRemoteAccess": True, "EnableAutomaticPortMapping": False}).ok
    assert api.post("/Startup/Complete").ok
    token = api.post("/Users/AuthenticateByName", data={"Username": "owner", "Pw": password}).json()["AccessToken"]
    headers = {"Authorization": f'{auth}, Token="{token}"'}
    assert api.post("/Users/New", headers=headers, data={"Name": "Alice", "Password": viewer}).ok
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
    api.dispose()


def check_player(public):
    assert public.get("/").ok
    credentials = {"Username": "Alice", "Pw": viewer}
    response = public.post("/Users/AuthenticateByName", headers={"Authorization": auth}, data=credentials)
    assert response.ok, response.status
    user = response.json()
    headers = {"Authorization": auth + ', Token="' + user["AccessToken"] + '"'}
    views = public.get("/UserViews", headers=headers, params={"userId": user["User"]["Id"]}).json()["Items"]
    assert len(views) == 1 and views[0]["Name"] == "Movies"
    result = public.get("/Items", headers=headers, params={
        "userId": user["User"]["Id"], "ParentId": views[0]["Id"], "Recursive": "true",
        "IncludeItemTypes": "Movie", "Fields": "MediaSources",
    }).json()["Items"]
    assert {film["Name"] for film in result} == {f"Film {port}" for port in sources}
    for film in result:
        response = public.get(f'/Videos/{film["Id"]}/stream?Static=true',
                              headers={**headers, "Range": "bytes=0-127"})
        assert response.status == 206 and len(response.body()) == 128 and response.body()[4:8] == b"ftyp"
    print(phase, "viewer reached both sources in a single library without an Umbrel cookie")


with sync_playwright() as pw:
    if phase == "install":
        for port in sources:
            seed(pw, port)
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    public = browser.new_context(base_url=origin).request
    for path in ("/ui", "/ui/login", "/ui/servers/list", "/ui/users/list", "/ui/settings"):
        response = public.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    info = public.get("/System/Info/Public").json()
    assert info["LocalAddress"] == origin
    assert info["ServerName"] == ("Jellyswarrm" if phase == "install" else "Movie Night")
    assert context.request.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/ui")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Jellyswarrm").click()
    page.fill("#username", "admin")
    page.fill("input[name=password]", admin)
    page.locator("form button[type=submit]").click()
    page.locator("#add-server").wait_for()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    assert any(c["name"] == "denny_jellyswarrm_ui" and c["path"] == "/ui" and c["httpOnly"] and c["secure"]
               for c in context.cookies())
    if phase == "install":
        expect(page.locator("#server-list")).to_contain_text("No servers configured")
        for port in sources:
            form = page.locator("#add-server")
            form.locator("[name=name]").fill(f"Source {port}")
            form.locator("[name=url]").fill(f"http://umbrel-host:{port}")
            form.locator("select").select_option("Proxy")
            form.locator("button[type=submit]").click()
            expect(page.locator("#server-list")).to_contain_text(f"Source {port}")
    expect(page.locator(".status-chip").filter(has_text="Online")).to_have_count(2)
    page.locator('a[hx-get="/ui/users"]').click()
    if phase == "install":
        form = page.locator("#add-user")
        form.locator("[name=username]").fill("Alice")
        form.locator("[name=password]").fill(viewer)
        form.locator("[name=enable_federation]").uncheck()
        form.locator("button[type=submit]").click()
        for index, port in enumerate(sources):
            mapping = page.locator('form[hx-post="/ui/users/mappings"]')
            mapping.locator("select").select_option(label=f"Source {port}")
            mapping.locator("[name=mapped_username]").fill("Alice")
            mapping.locator("[name=mapped_password]").fill(viewer)
            mapping.locator("button[type=submit]").click()
            expect(page.locator(".mapping-card")).to_have_count(index + 1)
    expect(page.locator(".mapping-card")).to_have_count(2)
    page.locator('a[hx-get="/ui/settings"]').click()
    expect(page.locator("[name=public_address]")).to_have_value(origin)
    expect(page.locator("[name=auto_create_users_on_login]")).not_to_be_checked()
    if phase == "install":
        page.fill("[name=server_name]", "Movie Night")
        with page.expect_response("**/ui/settings/save") as saved:
            page.locator("#settings-form button[type=submit]").click()
        assert saved.value.ok
    check_player(public)
    browser.close()
