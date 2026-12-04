"""Exercise the same HTTPS endpoint used by PinePods and external players."""
import base64
import hashlib
import json
import os
import ssl
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPSHandler, ProxyHandler, Request, build_opener

state = Path(os.environ["PINEPODS_TEST_STATE"])
origin = os.environ["PINEPODS_TEST_ORIGIN"]
client = build_opener(ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context(cafile=str(state / "ca.crt"))))
credentials = json.loads((state / "credentials.json").read_text())


def basic(user, password):
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def request(path, *, body=None, headers=None, method=None):
    fields = dict(headers or {})
    if body is not None:
        fields["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    with client.open(Request(origin + path, data=body, headers=fields, method=method), timeout=30) as response:
        return response.status, response.read()


def api(path, **kwargs):
    return json.loads(request(path, **kwargs)[1])


for attempt in range(120):
    try:
        health = api("/api/health")
        if health["database"] and health["redis"]:
            break
    except (URLError, OSError, ValueError):
        pass
    time.sleep(2)
else:
    raise RuntimeError("PinePods API did not become ready")

assert b".wasm" in request("/")[1]
assert api("/api/pinepods_check")["pinepods_instance"]
assert api("/api/data/self_service_status")["first_admin_created"]
login = api("/api/data/get_key", headers=basic("admin", credentials["defaultPassword"]))
user_id = login["user_id"]
key = login["retrieved_key"]
headers = {"Api-Key": key}
creating = sys.argv[1] == "create"
if creating:
    library = api("/api/data/add_local_podcast", headers=headers, body={
        "user_id": user_id, "directory_path": "library/Fieldnotes", "podcast_name": "Fieldnotes",
    })["data"]
    info = api("/api/sync/server", method="PUT", headers=headers, body={"enabled": True})
    assert info["server_url"] == origin and info["enabled"]
    password = api("/api/sync/server/app-passwords", headers=headers, body={"label": "Test phone"})["password"]
    (state / "library.json").write_text(json.dumps({"podcast": library["podcastid"], "phone": password}))
saved = json.loads((state / "library.json").read_text())
params = urlencode({"user_id": user_id, "podcast_id": saved["podcast"]})
episodes = api("/api/data/podcast_episodes?" + params, headers=headers)["episodes"]
assert len(episodes) == 1
episode = episodes[0]["Episodeid"]
if creating:
    api("/api/data/save_episode", headers=headers, body={"episode_id": episode, "user_id": user_id, "is_youtube": False})
assert any(item["episodeid"] == episode for item in api(f"/api/data/saved_episode_list/{user_id}", headers=headers)["saved_episodes"])
assert isinstance(api("/api/2/devices/admin.json", headers=basic("admin", saved["phone"])), list)
query = urlencode({"api_key": key, "user_id": user_id})
stream = f"/api/data/stream/{episode}?{query}"
fixture = (state / "fixture.wav").read_bytes()
assert hashlib.sha256(request(stream)[1]).digest() == hashlib.sha256(fixture).digest()
assert request(stream, headers={"Range": "bytes=0-63"}) == (206, fixture[:64])
try:
    request("/api/local-media/library/Fieldnotes/fixture.wav")
except HTTPError as error:
    assert error.code == 404
else:
    raise AssertionError("The source folder must only play via the authenticated stream endpoint")
print("Verified administrator login, local podcast, saved episode, audio seeking and gpodder access.")
