"""Exercise the real Umbrel HTTPS entry point and the application on both architectures."""
import hashlib
import json
import os
import ssl
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

state = Path(os.environ["RUNNER_TEMP"]) / "lemmy"
origin = (state / "origin").read_text().strip()
mode = os.environ["LEMMY_TEST_MODE"]
host = urllib.parse.urlsplit(origin).netloc if mode == "local" else "forum.example.test"
canonical = "https://" + host
creds = json.loads((state / "app.json").read_text())["credentials"]
client = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(state / "ca.crt"))),
)

def request(path, data=None, method=None, headers=None, token=None):
    fields = {"Host": host, **(headers or {})}
    if token:
        fields["Authorization"] = "Bearer " + token
    if isinstance(data, dict):
        data = json.dumps(data).encode()
        fields["Content-Type"] = "application/json"
    req = urllib.request.Request(origin + path, data=data, method=method, headers=fields)
    with client.open(req, timeout=20) as res:
        return res.headers, res.read()

def api(path, *args, **kwargs):
    return json.loads(request("/api/v3/" + path, *args, **kwargs)[1])

def wait_for(check, seconds=300):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if check():
                return
        except (OSError, ValueError):
            pass
        time.sleep(2)
    raise RuntimeError("Timed out waiting for " + check.__name__)

def welcome():
    return b"Choose your Lemmy address" in request("/umbrel-launch")[1]

def ready():
    return api("site")["site_view"]["local_site"]["site_setup"]

def form(password, domain=host):
    body = urllib.parse.urlencode({"mode": mode, "domain": domain, "password": password}).encode()
    return request("/umbrel-setup", body, headers={"Content-Type": "application/x-www-form-urlencoded"})

def expect_error(status, operation):
    try:
        operation()
    except urllib.error.HTTPError as error:
        assert error.code == status, (status, error.code)
    else:
        raise AssertionError("Expected HTTP " + str(status))

def upload(token):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 12, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress((b"\0" + b"\x40\x89\x61" * 16) * 12)) + chunk(b"IEND", b""))
    boundary = "umbrel-lemmy-media"
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="images[]"; filename="garden.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
            + png + f"\r\n--{boundary}--\r\n".encode())
    raw = request("/pictrs/image", body, headers={"Content-Type": "multipart/form-data; boundary=" + boundary}, token=token)[1]
    return "/pictrs/image/" + json.loads(raw)["files"][0]["file"]

creating = sys.argv[1] == "create"
if creating:
    wait_for(welcome)
    assert creds["defaultUsername"] == "admin" and 10 <= len(creds["defaultPassword"]) <= 60
    expect_error(403, lambda: form("wrong-owner-password"))
    if mode == "public":
        expect_error(400, lambda: form(creds["defaultPassword"], "https://invalid.example/path"))
    form(creds["defaultPassword"])

wait_for(ready)
site = api("site")
assert site["version"] == "0.19.21" and site["site_view"]["site"]["actor_id"] == canonical + "/"
assert site["site_view"]["local_site"]["federation_enabled"] == (mode == "public")
assert site["site_view"]["local_site"]["registration_mode"] == "Closed"
assert canonical.encode() in request("/umbrel-launch")[1]
token = api("user/login", {"username_or_email": creds["defaultUsername"], "password": creds["defaultPassword"]})["jwt"]
title = "Planning a community garden"
reply = "The east bed gets the best morning light."
if creating:
    community = api("community", {"name": "garden", "title": "Community Garden"}, token=token)["community_view"]["community"]
    post = api("post", {"community_id": community["id"], "name": title}, token=token)["post_view"]["post"]
    api("comment", {"post_id": post["id"], "content": reply}, token=token)
    path = upload(token)
    if mode == "local":
        image_post = api("post", {"community_id": community["id"], "name": "Garden photo", "url": canonical + path}, token=token)["post_view"]["post"]
        def preview_ready():
            post = api("post?id=" + str(image_post["id"]))["post_view"]["post"]
            return post.get("thumbnail_url") == canonical + path and (post.get("url_content_type") or "").startswith("image/")
        wait_for(preview_ready, 100)
    media_headers, picture = request(path)
    assert media_headers.get_content_type().startswith("image/")
    (state / "content.json").write_text(json.dumps({"id": post["id"], "image": path, "digest": hashlib.sha256(picture).hexdigest()}))

saved = json.loads((state / "content.json").read_text())
assert api("post?id=" + str(saved["id"]))["post_view"]["post"]["name"] == title
comments = api("comment/list?post_id=" + str(saved["id"]))["comments"]
assert any(item["comment"]["content"] == reply for item in comments)
assert hashlib.sha256(request(saved["image"])[1]).hexdigest() == saved["digest"]
def thread_visible():
    return title.encode() in request("/post/" + str(saved["id"]))[1]
wait_for(thread_visible)
if mode == "public":
    document = json.loads(request("/c/garden", headers={"Accept": "application/activity+json"})[1])
    assert document["type"] == "Group" and document["id"] == canonical + "/c/garden"
    query = urllib.parse.urlencode({"resource": "acct:admin@" + host})
    finger = json.loads(request("/.well-known/webfinger?" + query)[1])
    assert any(link.get("href") == canonical + "/u/admin" for link in finger["links"])
    assert json.loads(request("/nodeinfo/2.1")[1])["software"]["name"] == "lemmy"
print("Verified", mode, "setup, administrator login, community, thread, media and canonical URLs.")
