"""Fresh Umbrel sessions for the administrator and a standalone XC player."""
from pathlib import Path
import secrets
import ssl
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright


domain, phase, fixture = sys.argv[1:]
origin = f"https://{domain}:9191"
owner, password, xc = sys.stdin.read().split()
channel_id = Path(fixture) / "channel"
credentials = urllib.parse.urlencode({"username": "receiver", "password": xc})
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/api/accounts/initialize-superuser/", "/api/channels/channels/",
                  "/output/m3u", "/output/epg", "/hdhr/discover.json", "/proxy/ts/stream/1"]:
        reply = client.get(route, max_redirects=0)
        assert reply.status == 302 and "/app-auth" in reply.headers["location"], route
    assert client.post(f"https://{domain}/trpc/user.login", data={"password": owner},
                       headers={"Origin": f"https://{domain}"}).ok
    page = context.new_page()
    assert page.goto("/", wait_until="domcontentloaded").ok
    assert page.evaluate("window.isSecureContext")

    def submit(button):
        page.get_by_role("button", name=button, exact=True).wait_for(timeout=60000)
        page.locator('input[name="username"]').fill("manager")
        page.locator('input[name="password"]').fill(password)
        page.get_by_role("button", name=button, exact=True).click()

    if phase == "install":
        submit("Create Account")
    submit("Login")
    page.wait_for_url("**/channels", timeout=60000)
    page.get_by_text("TV Guide", exact=True).first.wait_for()
    token = page.evaluate("localStorage.getItem('accessToken')")
    assert token
    print(phase, "Umbrel authentication and Dispatcharr login passed")

    def create(route, data):
        res = client.post(route, data=data, headers={"Authorization": "Bearer " + token, "Origin": origin})
        assert res.status == 201, (route, res.status)
        return res.json()["id"]

    if phase == "install":
        create("/api/accounts/users/", {"username": "receiver", "user_level": 0,
               "password": secrets.token_hex(18), "custom_properties": {"xc_password": xc}})
        stream = create("/api/channels/streams/", {"name": "Test signal",
                        "url": "http://127.0.0.1:19292/test.ts"})
        cid = create("/api/channels/channels/", {"name": "Harbor TV", "channel_number": 12,
                                                 "user_level": 0, "streams": [stream]})
        channel_id.write_text(str(cid))
    cid = channel_id.read_text()
    page.reload(wait_until="domcontentloaded")
    page.get_by_text("Harbor TV", exact=True).first.wait_for(timeout=60000)
    print(phase, "channel list verified")

    # New request context. No Umbrel cookie, JWT or administrator credentials.
    tv = pw.request.new_context(base_url=origin)
    for route in ["/player_api.php", "/get.php", "/xmltv.php", f"/live/receiver/wrong/{cid}.ts"]:
        response = tv.get(route, max_redirects=0)
        assert response.status == 401, (route, response.status)
    info = tv.get("/player_api.php?" + credentials).json()
    assert info["user_info"]["auth"] == 1
    server = info["server_info"]
    assert (server["url"], str(server["port"]), server["server_protocol"]) == (domain, "9191", "https"), server
    playlist = tv.get("/get.php?" + credentials + "&type=m3u_plus&output=ts").text()
    assert playlist.startswith("#EXTM3U") and "Harbor TV" in playlist and "19292" not in playlist
    assert f"{origin}/xmltv.php?" in playlist
    assert f"{origin}/live/receiver/{xc}/{cid}" in playlist
    guide = ET.fromstring(tv.get("/xmltv.php?" + credentials).body())
    assert guide.tag == "tv"
    print(phase, "XC authentication, HTTPS playlist and XMLTV confirmed")

    # Read a sample instead of waiting for a live stream to end.
    tls = ssl.create_default_context(cafile=str(Path(fixture) / "ca.crt"))
    with urllib.request.urlopen(f"{origin}/live/receiver/{xc}/{cid}.ts", context=tls, timeout=60) as response:
        assert response.status == 200 and response.url.startswith(origin + "/live/")
        packet = response.read(188 * 32)
        assert len(packet) == 188 * 32 and packet[::188] == b"\x47" * 32
    print(phase, "received live MPEG-TS packets through the Umbrel gateway")
    tv.dispose()
    browser.close()
