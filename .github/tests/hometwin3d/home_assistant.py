"""Exercise the actual HA API on a throwaway umbrelOS runner."""
import http.cookiejar
import itertools
import json
from pathlib import Path
import secrets
import ssl
import sys
import time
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

    # Onboarding can accept logins before integrations have registered
    # their entities. Keep the same authenticated WebSocket throughout.
    ids = itertools.count(1)

    def await_state(expected):
        deadline = time.monotonic() + 60
        while True:
            response = request({"id": next(ids), "type": "get_states"})
            assert response["success"]
            state = next((s["state"] for s in response["result"] if s["entity_id"] == entity), None)
            if state == expected:
                return
            if time.monotonic() >= deadline:
                raise AssertionError(f"{entity} expected {expected}, last state {state}")
            time.sleep(1)

    await_state("off")
    assert request({"id": next(ids), "type": "call_service", "domain": "input_boolean",
                    "service": "turn_on", "service_data": {"entity_id": entity}})["success"]
    await_state("on")
