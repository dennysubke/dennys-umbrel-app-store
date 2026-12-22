"""Exercise the administrator UI and a separate, cookie-free launcher client."""
import io
import sys
import zipfile
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28400"
owner, password = (sys.stdin.readline().strip() for _ in range(2))
username = "LANHost"
first = phase == "install"
expect.set_options(timeout=45000)

# Deterministic test data so the second run can compare the saved bytes.
archive = io.BytesIO()
with zipfile.ZipFile(archive, "w") as fixture:
    fixture.writestr(zipfile.ZipInfo("readme.txt"), b"Game library fixture\n")
payload = archive.getvalue()


def value(result, key):
    return {k.lower(): v for k, v in result.items()}[key.lower()]


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = pw.request.new_context(base_url=origin)
    for path in ("/Dashboard", "/Login", "/FirstTimeSetup", "/FirstTimeSetup/Administrator",
                 "/_blazor/negotiate", "/api/Auth/Register", "/api/Archives", "/api/Logs", "/_validate"):
        r = client.get(path, max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
    ping = client.head("/", headers={"X-Ping": "umbrel123"}, max_redirects=0)
    assert ping.ok and ping.headers.get("x-pong") == "321lerbmu"
    assert ping.headers.get("x-api-version", "").startswith("2.2.2")
    settings = client.get("/api/Settings").json()
    assert value(value(settings, "authentication"), "allowRegistration") is False
    assert value(value(settings, "ipxRelay"), "enabled") is False
    assert client.get("/api/Library", max_redirects=0).status == 401
    assert client.post("/rpc/negotiate?negotiateVersion=1", max_redirects=0).status == 401
    print("Verified setup isolation, disabled registration and the launcher handshake on", phase)

    assert context.request.post(base + "/trpc/user.login",
                                data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    # Report only paths and HTTP status codes. Query strings may carry credentials.
    def report(response):
        url = urlsplit(response.url)
        if response.request.resource_type == "document" or response.status >= 400:
            print("Browser", response.status, url.scheme, url.path[:100])

    page.on("response", report)
    page.on("pageerror", lambda e: print("Page error", e.name))
    page.goto("/FirstTimeSetup", wait_until="domcontentloaded")
    assert urlsplit(page.url).scheme == "https"
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open LANCommander").click()
        page.wait_for_url(origin + "/FirstTimeSetup")
    if first:
        expect(page.locator(".first-time-setup")).to_be_visible()
        page.locator(".first-time-setup-actions button[type=submit]").click()
        page.wait_for_url("**/FirstTimeSetup/Paths")
        page.locator(".first-time-setup-actions button[type=submit]").click()
        page.wait_for_url("**/FirstTimeSetup/Metadata")
        page.get_by_role("button", name="Skip", exact=True).click()
        page.wait_for_url("**/FirstTimeSetup/Administrator")
        page.locator('.first-time-setup input:not([type="hidden"]):visible').first.fill(username)
        fields = page.locator('.first-time-setup input[type="password"]:visible')
        expect(fields).to_have_count(2)
        for i in range(2):
            fields.nth(i).fill(password)
        page.locator(".first-time-setup-actions button[type=submit]").click()
    page.locator('#account input[autocomplete="username"]').fill(username)
    page.locator('#account input[autocomplete="current-password"]').fill(password)
    page.locator("#login-submit").click()
    expect(page.locator(".dashboard-stats")).to_be_visible()
    print("Verified administrator sign-in and the dashboard on", phase)

    login = client.post("/api/Auth/Login", data={"username": username, "password": password}, max_redirects=0)
    assert login.ok, login.status
    headers = {"Authorization": "Bearer " + value(login.json(), "accessToken"), "X-API-Version": "2.2.2"}
    assert client.post("/api/Auth/Validate", headers=headers).ok
    assert isinstance(client.get("/api/Library", headers=headers).json(), list)
    for hub in ("/rpc", "/hubs/chat"):
        result = client.post(hub + "/negotiate?negotiateVersion=1", headers=headers)
        assert result.ok and "connectionId" in result.json(), hub

    if first:
        upload = client.post("/api/Upload/Init", headers=headers, data={})
        assert upload.ok, upload.status
        key = value(upload.json(), "key")
        part = client.post("/api/Upload/Chunk", headers=headers, multipart={
            "Start": "0", "End": str(len(payload)), "Total": str(len(payload)), "Key": key,
            "File": {"name": "library.zip", "mimeType": "application/zip", "buffer": payload},
        })
        assert part.ok, part.status
    # The test upload is not linked to a game. Read its ID through the
    # administrator session, keeping the global archive index behind Umbrel.
    listing = context.request.get("/api/Archives", headers=headers, max_redirects=0)
    assert listing.ok and "application/json" in listing.headers.get("content-type", ""), (
        listing.status, listing.headers.get("content-type"), urlsplit(listing.headers.get("location", "")).path)
    records = listing.json()
    assert len(records) == 1
    if first:
        assert value(records[0], "objectKey") == key
    url = "/Download/Archive/" + value(records[0], "id")
    denied = client.get(url, max_redirects=0)
    assert denied.status == 401, denied.status
    download = client.get(url, headers=headers, max_redirects=0)
    assert download.ok and download.body() == payload, (download.status, len(download.body()))
    print("Verified launcher login, library, hub negotiation and authenticated ZIP download on", phase)
    browser.close()
