"""Use the HTTPS gateway and the credentials from Umbrel on both starts."""
import json
import os
import sys
from pathlib import Path

import requests

state = Path(os.environ["ZULIP_TEST_DIR"])
origin = os.environ["ZULIP_TEST_ORIGIN"]
details = json.loads((state / "details.json").read_text())
credentials = details["credentials"]
first = sys.argv[1] == "install"
password = credentials["password"] if first else "Changed-Only-In-Zulip-8958"
session = requests.Session()
session.trust_env = False
session.verify = str(state / "ca.crt")


def api(method, endpoint, **kwargs):
    response = session.request(method, origin + "/api/v1/" + endpoint, timeout=40, **kwargs)
    response.raise_for_status()
    result = response.json()
    assert result["result"] == "success"
    return result


server = api("GET", "server_settings")
assert server["zulip_version"] == "13.5"
assert server["realm_url"] == origin
login = api("POST", "fetch_api_key", data={"username": credentials["username"], "password": password})
session.auth = (login["email"], login["api_key"])
assert api("GET", "users/me")["is_owner"]
record = state / "message.json"
if first:
    upload = api("POST", "user_uploads", files={"file": ("sample.txt", b"Zulip upload")})["url"]
    assert upload.startswith("/user_uploads/")
    queue = api("POST", "register", data={"event_types": '["message"]'})
    message = api("POST", "messages", data={
        "type": "stream",
        "to": json.dumps("general"),
        "topic": "First discussion",
        "content": f"Saved on Umbrel [sample.txt]({upload})",
    })
    events = api("GET", "events", params={
        "queue_id": queue["queue_id"],
        "last_event_id": queue["last_event_id"],
    })
    assert any(e.get("message", {}).get("id") == message["id"] for e in events["events"])
    record.write_text(json.dumps({"id": message["id"], "upload": upload}))

saved = json.loads(record.read_text())
message = api("GET", f"messages/{saved['id']}")["message"]
assert "Saved on Umbrel" in message["content"] and message["subject"] == "First discussion"
assert session.get(origin + saved["upload"], timeout=20).content == b"Zulip upload"
print("Verified owner access, topic and uploaded file on", sys.argv[1])
