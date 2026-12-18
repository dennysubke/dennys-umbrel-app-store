"""Exercise the actual HA API on a throwaway umbrelOS runner."""
import http.cookiejar
import json
from pathlib import Path
import secrets
import ssl
import sys
import urllib.parse
import urllib.request

from websockets.sync.client import connect

directory, domain, gateway = sys.argv[1:]
base = f"http://{gateway}:8123"
origin = f"https://{domain}:13034"
client_id = "http://localhost:8123/"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post(path, payload, form=False):
    data = urllib.parse.urlencode(payload) if form else json.dumps(payload)
    mime = "application/x-www-form-urlencoded" if form else "application/json"
    req = urllib.request.Request(base + path, data.encode(), {"Content-Type": mime})
    with opener.open(req, timeout=30) as resp:
        return json.load(resp)


code = post("/api/onboarding/users", {
    "name": "Demo", "username": "demo", "password": secrets.token_hex(24),
    "language": "en", "client_id": client_id,
})["auth_code"]
token = post("/auth/token", {
    "grant_type": "authorization_code", "client_id": client_id, "code": code,
}, form=True)["access_token"]
jar = http.cookiejar.MozillaCookieJar(str(Path(directory) / "cookies"))
jar.load(ignore_discard=True)
req = urllib.request.Request(origin + "/ha-ws")
jar.add_cookie_header(req)
cookie = req.get_header("Cookie")
assert cookie
tls = ssl.create_default_context(cafile=str(Path(directory) / "ca.crt"))
with connect(f"wss://{domain}:13034/ha-ws", origin=origin, ssl=tls, proxy=None,
             additional_headers={"Cookie": cookie}, open_timeout=15) as ws:
    def receive():
        return json.loads(ws.recv(timeout=12))

    def request(payload):
        ws.send(json.dumps(payload))
        return receive()

    assert receive()["type"] == "auth_required"
    assert request({"type": "auth", "access_token": token})["type"] == "auth_ok"
    entity = "input_boolean.test_lamp"

    def state(msg_id):
        states = request({"id": msg_id, "type": "get_states"})["result"]
        return next(s["state"] for s in states if s["entity_id"] == entity)

    assert state(1) == "off"
    assert request({"id": 2, "type": "call_service", "domain": "input_boolean",
                    "service": "turn_on", "service_data": {"entity_id": entity}})["success"]
    assert state(3) == "on"
