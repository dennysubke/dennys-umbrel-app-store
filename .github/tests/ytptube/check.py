"""Exercise the actual YTPTube API in the disposable app container, without calling YouTube."""
import base64
import functools
import http.cookiejar
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def api(endpoint, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        "http://127.0.0.1:8081/api/" + endpoint, data=data, headers={"Content-Type": "application/json"}
    )
    with client.open(request, timeout=30) as response:
        return json.load(response)


def history():
    if legacy:
        return api("history/")["history"]
    return api("history/?type=done")["items"]


phase, scenario = sys.argv[1:3]
legacy = phase == "legacy"
channel = sys.argv[3] if len(sys.argv) > 3 else ""
if legacy:
    cred = f"{os.environ['YTP_AUTH_USERNAME']}:{os.environ['YTP_AUTH_PASSWORD']}"
    client.addheaders = [("Authorization", "Basic " + base64.b64encode(cred.encode()).decode())]
else:
    assert os.environ.get("YTP_YTDLP_VERSION", "") == channel
    assert os.environ["YTP_YTDLP_AUTO_UPDATE"] == "true"
    assert api("auth/login", {"username": "admin", "password": os.environ["YTP_AUTH_PASSWORD"]})["user"]
    config = api("system/configuration")["app"]
    print(phase, "yt-dlp", config["ytdlp_version"], config["ytdlp_channel"] or "stable", flush=True)
    assert config["ytdlp_version"] and config["ytdlp_channel"] == channel
    if channel:
        assert config["ytdlp_revision"] == channel.split("@")[1]
        sys.path.insert(0, "/app")
        import app  # Load the same package path as the server.
        from yt_dlp import downloader
        assert "sabr" in downloader.PROTOCOL_MAP
        print("SABR downloader registered", flush=True)

if phase in ("download", "legacy"):
    name = "legacy" if legacy else "sample"
    # Generate a silent clip locally and serve it only on this container's loopback interface.
    with tempfile.TemporaryDirectory() as root:
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=160x90:r=10:d=1",
                        "-c:v", "mpeg4", f"{root}/{name}.mp4"], check=True)
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            url = f"http://127.0.0.1:{server.server_port}/{name}.mp4"
            api("history/", {"url": url, "template": f"{name}.%(ext)s", "auto_start": True})
            for _ in range(90):
                if any(item.get("url") == url for item in history()):
                    break
                time.sleep(1)
            server.shutdown()

items = history()
print("Download states", [item["status"] for item in items], flush=True)
expected = ["legacy"] if scenario == "upgrade" else []
if not legacy:
    expected.append("sample")
for name in expected:
    assert any(item["status"] == "finished" and item["url"].endswith(f"/{name}.mp4") for item in items), name
    clip = next(pathlib.Path("/downloads").rglob(f"{name}.mp4"))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(clip), "-f", "null", "-"], check=True)
