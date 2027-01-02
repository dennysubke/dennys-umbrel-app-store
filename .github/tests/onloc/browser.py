"""Use an isolated umbrelOS installation and a synthetic Android client."""
from pathlib import Path
import os
import sys
from playwright.sync_api import expect, sync_playwright

domain, phase, folder = sys.argv[1:]
assert os.getenv("GITHUB_ACTIONS") == "true" and domain.endswith(".local")
owner, password = sys.stdin.read().splitlines()
base = "https://" + domain
origin = base + ":6144"
credentials = {"username": "MapTest", "password": password}
token_file = Path(folder) / "access-token"
avatar_file = Path(folder) / "avatar-url"
expect.set_options(timeout=30000)


def verify(client, admin, page):
    for path in ["/", "/devices", "/docs", "/api/users/admin", "/api/settings", "/api/avatars"]:
        resp = client.get(path, max_redirects=0)
        assert resp.status == 302 and "/app-auth" in resp.headers["location"], (path, resp.status)
    resp = client.post("/api/auth/register", data={}, max_redirects=0)
    assert resp.status == 302 and "/app-auth" in resp.headers["location"], resp.status
    for path in ["/api/devices", "/api/devices/shared", "/api/users/info", "/api/locations"]:
        assert client.get(path, max_redirects=0).status == 401, path
    for path in ["/api/locations", "/api/locations/batch", "/api/devices/1/ring"]:
        assert client.post(path, data={}, max_redirects=0).status == 401, path
    status = client.get("/api/status", max_redirects=0).json()
    assert status["version"] == "1.4.1" and status["is_setup"] == (phase == "restart")
    assert admin.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert admin.get("/api/health").json()["status"] == "ok"
    print("Umbrel protects registration, web pages and admin. Android data requires Onloc credentials.")
    if phase == "install":
        first = admin.post("/api/auth/register", data=credentials)
        assert first.status == 201 and first.json()["user"]["admin"]
    assert client.get("/api/status").json()["registration"] is False
    assert admin.post("/api/auth/register", data=credentials).status == 403
    result = client.post("/api/auth/login", data=credentials, max_redirects=0)
    assert result.status == 200 and result.json()["user"]["admin"]
    tokens = result.json()
    refreshed = client.post("/api/auth/refresh", data={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status == 200
    if phase == "install":
        token_file.write_text(refreshed.json()["access_token"])
    headers = {"Authorization": "Bearer " + token_file.read_text()}
    assert client.get("/api/users/info", headers=headers).ok
    if phase == "install":
        device = client.post("/api/devices", data={
            "name": "Field phone", "icon": "cellphone", "can_ring": True,
        }, headers=headers)
        assert device.status == 201
        key = device.json()["device"]["id"]
        sample = {"device_id": key, "latitude": 53.075, "longitude": 8.805, "battery": 76}
        assert client.post("/api/locations", data=sample, headers=headers).ok
        batch = [dict(sample, latitude=53.076, battery=75)]
        assert client.post("/api/locations/batch", data={"locations": batch}, headers=headers).ok
        avatar = admin.post("/api/avatars", headers=headers, multipart={
            "avatar": {"name": "test.png", "mimeType": "image/png", "buffer": admin.get("/onloc-icon192.png").body()}
        })
        assert avatar.ok, avatar.status
        avatar_file.write_text(avatar.json()["avatar"]["url"])
    assert client.get("/" + avatar_file.read_text()).body() == admin.get("/onloc-icon192.png").body()
    devices = client.get("/api/devices", headers=headers).json()["devices"]
    assert len(devices) == 1 and devices[0]["name"] == "Field phone"
    key = devices[0]["id"]
    locations = client.get("/api/locations", headers=headers).json()["locations"]
    assert sorted(x["battery"] for x in locations) == [75, 76]
    print("Login, refresh, device, single and batch locations and avatar verified.")
    # An Android client uses Socket.IO without the owner's Umbrel cookie.
    ws = "/ws/?EIO=4&transport=polling"
    hello = client.get(ws, max_redirects=0)
    assert hello.status == 200 and hello.text().startswith('0{"sid":')
    page.goto("/devices")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("input").nth(0).fill(credentials["username"])
    page.locator("input").nth(1).fill(password)
    page.locator("input").nth(1).press("Enter")
    expect(page.get_by_text("Field phone", exact=True).first).to_be_visible()
    page.goto("/devices")
    page.get_by_text("Field phone", exact=True).first.click()
    expect(page.get_by_role("button", name="Ring", exact=True)).to_be_visible()
    print(phase, "Browser login, device controls and mobile Socket.IO handshake verified.")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    # Keep even fictional test positions away from public map and geocoding servers.
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
    client = pw.request.new_context(base_url=origin)
    verify(client, context.request, context.new_page())
    client.dispose()
    browser.close()
