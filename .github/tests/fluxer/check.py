"""Exercise a disposable Fluxer instance through umbrelOS LAN ingress."""
import json
import os
from pathlib import Path
import secrets
import ssl
import sys
from time import monotonic
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from websockets.sync.client import connect

domain, stage = sys.argv[1:]
origin = f"https://{domain}:8984"
folder = Path(os.environ["RUNNER_TEMP"]) / "fluxer"
tls = ssl.create_default_context(cafile=str(folder / "ca.crt"))
session = None


def request(path, data=None, method=None):
    headers = {"Content-Type": "application/json", "Origin": origin}
    if session:
        headers["Authorization"] = session
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(origin + path, body, headers, method=method)
    try:
        with urllib.request.urlopen(req, context=tls, timeout=30) as response:
            if response.status != 204:
                return json.load(response)
    except urllib.error.HTTPError as error:
        print(req.get_method(), path, error.code, flush=True)
        if error.headers.get_content_type() == "application/json":
            result = json.load(error)
            print(result.get("code"), [(e.get("path"), e.get("code")) for e in result.get("errors", [])])
        raise


def api(path, *args):
    return request("/api/v1/" + path, *args)


meta = request("/.well-known/fluxer")
assert meta["features"]["self_hosted"] and meta["features"]["voice_enabled"]
for key in ("api", "gateway", "webapp", "media"):
    endpoint = urlsplit(meta["endpoints"][key])
    assert endpoint.hostname == domain and endpoint.port == 8984, (key, endpoint)
    assert endpoint.scheme in ("https", "wss")
state = folder / "state.json"
content = "Meet at the north pier for the photo walk."
if stage == "install":
    token = json.loads((folder / "details.json").read_text())["credentials"]["password"]
    assert meta["app_public"]["setup"]["setup_token_required"]
    assert token not in json.dumps(meta)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(locale="en-US")
        page.goto(origin)
        page.get_by_role("button", name="Get started", exact=True).click(timeout=60000)
        page.get_by_role("textbox").first.fill(token)
        page.get_by_role("button", name="Continue", exact=True).click()
        page.get_by_text("How will people sign in?", exact=True).first.wait_for()
        print("Verified HTTPS and Umbrel setup token in Chromium", flush=True)
        page.get_by_text("With a username", exact=True).first.click()
        page.get_by_role("button", name="Continue", exact=True).click()
        page.locator('input[name="username"]').fill("harbour")
        password = secrets.token_hex(18)
        for name in ("password", "confirm_password"):
            page.locator(f'input[name="{name}"]').fill(password)
        # Complete registration in the stock web client, including its ALTCHA check.
        with page.expect_response(
            lambda r: urlsplit(r.url).path.endswith("/auth/register") and r.status == 200,
            timeout=90000,
        ) as registration:
            page.get_by_role("button", name="Create account", exact=True).click()
        session = registration.value.json()["token"]
        browser.close()
    print("Created the first admin through the Fluxer web client", flush=True)
    api("admin/instance/config", {
        "registration": {"mode": "closed"}, "app_public": {"setup": {"configured": True}},
    }, "PATCH")
    guild = api("guilds", {"name": "Harbour photo club"})
    channel = api(f"guilds/{guild['id']}/channels", {"name": "photo-walks", "type": 0})
    path = f"channels/{channel['id']}/messages"
    # A user must start a real gateway session before sending the first message.
    gateway = meta["endpoints"]["gateway"]
    assert gateway.startswith("wss://")
    gateway += ("&" if "?" in gateway else "?") + "v=1&encoding=json"
    with connect(gateway, ssl=tls, origin=origin, proxy=None, max_size=8 * 1024**2) as ws:
        assert json.loads(ws.recv(timeout=15))["op"] == 10
        ws.send(json.dumps({"op": 2, "d": {
            "token": session, "initial_guild_id": guild["id"],
            "properties": {"os": "Linux", "browser": "Umbrel CI", "device": "desktop"},
        }}))
        deadline = monotonic() + 25
        while True:
            event = json.loads(ws.recv(timeout=max(0, deadline - monotonic())))
            if event.get("t") == "READY":
                assert event["d"]["session_id"]
                break
        print("Established an authenticated WebSocket session through Umbrel", flush=True)
        message = api(path, {"content": content})
        assert message["content"] == content
    state.write_text(json.dumps([session, path + "/" + message["id"]]))
else:
    assert meta["app_public"]["setup"]["configured"]
    session, path = json.loads(state.read_text())
    assert api("users/@me")["username"] == "harbour"
    assert api("admin/instance/config")["registration"]["mode"] == "closed"
    assert api(path)["content"] == content
    print("Verified account, registration policy and message after restart")
