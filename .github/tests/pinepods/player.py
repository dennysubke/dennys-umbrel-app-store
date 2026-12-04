"""Exercise the same HTTPS endpoint used by PinePods and external players."""
import base64
import json
import os
import ssl
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPSHandler, ProxyHandler, Request, build_opener

state = Path(os.environ["PINEPODS_TEST_STATE"])
origin = os.environ["PINEPODS_TEST_ORIGIN"]
client = build_opener(ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context(cafile=str(state / "ca.crt"))))
credentials = json.load(sys.stdin)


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


def sign_in():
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
    return login["user_id"], {"Api-Key": login["retrieved_key"]}


def podcast_episode(user_id, podcast_id, headers):
    params = urlencode({"user_id": user_id, "podcast_id": podcast_id})
    episodes = api("/api/data/podcast_episodes?" + params, headers=headers)["episodes"]
    assert len(episodes) == 1
    return episodes[0]


def verify_library(user_id, headers, podcast_id, phone_password):
    row = podcast_episode(user_id, podcast_id, headers)
    episode = row["Episodeid"]
    assert row["Listenduration"] == 1
    saved = api(f"/api/data/saved_episode_list/{user_id}", headers=headers)["saved_episodes"]
    assert any(item["episodeid"] == episode for item in saved)
    devices = api("/api/2/devices/admin.json", headers=basic("admin", phone_password))
    assert any(d["id"] == "phone" and d["caption"] == "Test phone" for d in devices)
    query = urlencode({"api_key": headers["Api-Key"], "user_id": user_id})
    stream = f"/api/data/stream/{episode}?{query}"
    fixture = (state / "fixture.wav").read_bytes()
    assert request(stream)[1] == fixture
    assert request(stream, headers={"Range": "bytes=0-63"}) == (206, fixture[:64])
    try:
        request("/api/local-media/library/Fieldnotes/fixture.wav")
    except HTTPError as error:
        assert error.code == 404
    else:
        raise AssertionError("The source folder must only play via the authenticated stream endpoint")


user_id, headers = sign_in()
library = api("/api/data/add_local_podcast", headers=headers, body={
    "user_id": user_id, "directory_path": "library/Fieldnotes", "podcast_name": "Fieldnotes",
})["data"]
podcast_id = library["podcastid"]
episode_id = podcast_episode(user_id, podcast_id, headers)["Episodeid"]
api("/api/data/record_listen_duration", headers=headers, body={
    "episode_id": episode_id, "user_id": user_id, "listen_duration": 1, "episode_duration": 2,
})
api("/api/data/save_episode", headers=headers, body={"episode_id": episode_id, "user_id": user_id, "is_youtube": False})
info = api("/api/sync/server", method="PUT", headers=headers, body={"enabled": True})
assert info["server_url"] == origin and info["enabled"]
phone_password = api("/api/sync/server/app-passwords", headers=headers, body={"label": "Test phone"})["password"]
api("/api/2/devices/admin/phone.json", headers=basic("admin", phone_password), body={"caption": "Test phone", "type": "mobile"})
verify_library(user_id, headers, podcast_id, phone_password)

for action in ("stop", "start"):
    subprocess.run(["docker", "exec", "pinepods-host", "umbreld", "client", f"apps.{action}.mutate",
                    "--appId", "denny-pinepods"], check=True)
user_id, headers = sign_in()
verify_library(user_id, headers, podcast_id, phone_password)
print("Verified administrator login, local podcast, playback position, saved episode and gpodder device after restart.")
