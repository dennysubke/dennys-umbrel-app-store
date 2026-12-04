"""Install through Umbrel, then exercise PeerTube through its HTTPS gateway."""
import json
import os
import ssl
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import HTTPSHandler, ProxyHandler, Request, build_opener

state = Path(os.environ["RUNNER_TEMP"]) / "peertube"
origin = (state / "origin").read_text().strip()
public = os.environ["PEERTUBE_TEST_MODE"] == "public"
authority = "video.example.test" if public else urlsplit(origin).netloc
canonical = "https://" + authority
credentials = json.loads((state / "credentials.json").read_text())
client = build_opener(ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context(cafile=str(state / "ca.crt"))))
base = "/api/v1/"


def request(path, body=None, headers=None, method=None, token=None):
    fields = {"Host": authority, **(headers or {})}
    if token:
        fields["Authorization"] = "Bearer " + token
    if isinstance(body, dict):
        fields["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    with client.open(Request(origin + path, data=body, method=method, headers=fields), timeout=30) as reply:
        return reply.status, reply.read()


def api(path, **kwargs):
    return json.loads(request(base + path, **kwargs)[1])


def form(path, fields):
    return request(path, urlencode(fields).encode(), {"Content-Type": "application/x-www-form-urlencoded"})


def wait(check, timeout=300):
    deadline = time.monotonic() + timeout
    last_error = None
    while time.monotonic() < deadline:
        try:
            result = check()
            if result:
                return result
        except (URLError, OSError, ValueError) as error:
            last_error = error
        time.sleep(2)
    raise RuntimeError("Timed out waiting for " + check.__name__) from last_error


def expect_status(code, operation):
    try:
        operation()
    except HTTPError as error:
        assert error.code == code, (error.code, code)
        return
    raise AssertionError("Expected HTTP " + str(code))


def setup(password, mode, domain):
    return form("/umbrel-setup", {"password": password, "mode": mode, "domain": domain})


def upload(channel, token):
    boundary = "umbrel-peertube-multipart"
    parts = []
    for name, value in {"name": "Umbrel playback test", "channelId": str(channel), "privacy": "1"}.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.extend([f'--{boundary}\r\nContent-Disposition: form-data; name="videofile"; filename="film.mp4"\r\nContent-Type: video/mp4\r\n\r\n'.encode(),
                  (state / "test.mp4").read_bytes(), f'\r\n--{boundary}--\r\n'.encode()])
    return api("videos/upload", body=b"".join(parts), headers={"Content-Type": "multipart/form-data; boundary=" + boundary}, token=token)["video"]["uuid"]


def check_media():
    video = api("videos/" + uuid)
    assert video["name"] == "Umbrel playback test" and video["channel"]["id"] == channel
    assert video["url"].startswith(canonical + "/")
    if video["state"]["id"] != 1 or not video["streamingPlaylists"]:
        return False
    playlist = video["streamingPlaylists"][0]
    master_url = playlist["playlistUrl"]
    assert master_url.startswith(canonical + "/")
    master = request(urlsplit(master_url).path)[1].decode()
    variant = next(line for line in master.splitlines() if line and not line.startswith("#"))
    variant_url = urljoin(master_url, variant)
    manifest = request(urlsplit(variant_url).path)[1].decode()
    assert "#EXTINF:" in manifest
    segment = next(line for line in manifest.splitlines() if line and not line.startswith("#"))
    status, sample = request(urlsplit(urljoin(variant_url, segment)).path, headers={"Range": "bytes=0-63"})
    assert status == 206 and len(sample) == 64
    full_media = request(urlsplit(playlist["files"][0]["fileUrl"]).path)[1]
    subprocess.run(["docker", "exec", "-i", "peertube-host", "docker", "exec", "-i", "denny-peertube_web_1",
                    "ffmpeg", "-v", "error", "-i", "pipe:0", "-map", "0:v:0", "-frames:v", "1", "-f", "null", "-"],
                   input=full_media, check=True, timeout=30)
    assert b"<html" in request("/w/" + video["shortUUID"])[1]
    return True


def test_broadcast(token):
    config = api("config/custom", token=token)
    config["live"]["enabled"] = True
    config["currentPassword"] = credentials["defaultPassword"]
    api("config/custom", body=config, method="PUT", token=token)
    live_id = api("videos/live", body={"name": "Umbrel live test", "channelId": channel, "privacy": 1}, token=token)["video"]["uuid"]
    live = api("videos/live/" + live_id, token=token)
    endpoint = urlsplit(live["rtmpUrl"])
    assert endpoint.hostname == urlsplit(canonical).hostname and endpoint.port == 19355
    # Send the fixture to the published host port, as an external encoder would.
    host = ["docker", "exec", "peertube-host", "docker"]
    image = subprocess.check_output(host + ["inspect", "-f", "{{.Config.Image}}", "denny-peertube_web_1"], text=True).strip()
    ingest = "rtmp://127.0.0.1:19355" + endpoint.path.rstrip("/") + "/" + live["streamKey"]
    with (state / "test.mp4").open("rb") as clip:
        subprocess.run(["docker", "exec", "-i", "peertube-host", "docker", "run", "--rm", "-i", "--network", "host", "--entrypoint", "ffmpeg", image,
                        "-nostdin", "-hide_banner", "-loglevel", "error", "-re", "-i", "pipe:0", "-c", "copy", "-f", "flv", ingest],
                       stdin=clip, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=50)
    def recorded_session():
        return api("videos/live/" + live_id + "/sessions", token=token)["total"] > 0
    wait(recorded_session, 60)


creating = sys.argv[1] == "create"
if creating:
    def welcome():
        return b"Choose your PeerTube address" in request("/umbrel-launch")[1]
    print("Opening the first-run form through Umbrel HTTPS", flush=True)
    wait(welcome)
    assert credentials["defaultUsername"] == "root" and len(credentials["defaultPassword"]) == 32
    expect_status(403, lambda: setup("wrong-password", "local", ""))
    expect_status(400, lambda: setup(credentials["defaultPassword"], "public", "https://invalid.example/path"))
    # The browser follows a 303 to the launcher. PeerTube can be starting then.
    try:
        setup(credentials["defaultPassword"], "public" if public else "local", authority if public else "")
    except HTTPError as error:
        if error.code != 503:
            raise

def server_config():
    return api("config")


print("Waiting for the PeerTube API", flush=True)
config = wait(server_config)
assert config["serverVersion"] == "9.0.0" and not config["signup"]["allowed"]
assert config["federation"]["enabled"] is public and config["live"]["rtmp"]["port"] == 19355
assert config["videoStudio"]["enabled"]
assert (canonical + "/").encode() in request("/umbrel-launch")[1]
oauth = api("oauth-clients/local")
_, raw = form(base + "users/token", {**oauth, "username": "root", "password": credentials["defaultPassword"],
                                    "response_type": "code", "grant_type": "password", "scope": "upload"})
token = json.loads(raw)["access_token"]
me = api("users/me", token=token)
channel = me["videoChannels"][0]["id"]
assert me["username"] == "root"
if public:
    channel_name = me["videoChannels"][0]["name"]
    query = urlencode({"resource": "acct:" + channel_name + "@" + authority})
    finger = json.loads(request("/.well-known/webfinger?" + query)[1])
    actor_url = next(link["href"] for link in finger["links"] if link["rel"] == "self")
    assert actor_url.startswith(canonical + "/")
    actor = json.loads(request(urlsplit(actor_url).path, headers={"Accept": "application/activity+json"})[1])
    assert actor["id"] == actor_url and actor["preferredUsername"] == channel_name
if creating:
    assert not config["live"]["enabled"]
    print("Uploading a verification film to the root channel", flush=True)
    uuid = upload(channel, token)
    (state / "video").write_text(uuid)
else:
    uuid = (state / "video").read_text()
    assert config["live"]["enabled"]
print("Checking the watch page, HLS playlists and media range requests", flush=True)
wait(check_media)
if creating:
    print("Checking live ingest through the published RTMP port", flush=True)
    test_broadcast(token)
