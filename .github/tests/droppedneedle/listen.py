"""Check the first account, library, streaming and saved state through the app URL."""
import http.cookiejar
import json
import math
import os
import struct
import sys
import time
import wave
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

fixture = Path(os.environ["NEEDLE_FIXTURE"])
origin = os.environ.get("NEEDLE_ORIGIN", "").rstrip("/")
dashboard = os.environ.get("NEEDLE_DASHBOARD")
account = {"username": "listener", "password": "disposable-listener-passphrase"}


def session():
    return build_opener(ProxyHandler({}), HTTPCookieProcessor(http.cookiejar.CookieJar()))


def read(client, path, *, base=origin, body=None, method=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    request_headers = {"Content-Type": "application/json", "Origin": base, **(headers or {})}
    req = Request(base + path, data=data, method=method, headers=request_headers)
    with client.open(req, timeout=15) as result:
        return result.read()


def api(client, path, **kwargs):
    return json.loads(read(client, path, **kwargs))


def wait_for(check, seconds=100):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            result = check()
            if result:
                return result
        except (URLError, TimeoutError):
            pass
        time.sleep(2)
    raise RuntimeError(f"Timed out waiting for {check.__name__}")


def write_track():
    with wave.open(str(fixture / "track.wav"), "wb") as track:
        track.setparams((1, 2, 8000, 0, "NONE", ""))
        track.writeframes(b"".join(struct.pack("<h", round(4096 * math.sin(i * 2 * math.pi * 220 / 8000))) for i in range(16000)))


def listen(create):
    owner = session()
    wait_for(lambda: read(owner, "/health"))
    assert b"DroppedNeedle" in read(owner, "/login")
    assert api(owner, "/api/v3/auth/setup/status")["setup_required"] == create
    if create:
        if dashboard:
            # The first account belongs to the Umbrel owner even when the URL is known.
            try:
                read(owner, "/api/v3/auth/setup", body=account)
            except HTTPError as error:
                assert error.code in (401, 403, 405), error.code
            assert api(owner, "/api/v3/auth/setup/status")["setup_required"]
            read(owner, "/trpc/user.login", base=dashboard, body={"password": "disposable-needle-owner"})
            assert b"DroppedNeedle" in read(owner, "/")
        assert api(owner, "/api/v3/auth/setup", body=account)["user"]["role"] == "admin"

    # No Umbrel owner cookie in the listener and music-player sessions.
    listener = session()
    assert api(listener, "/api/v3/auth/login", body=account)["user"]["username"] == account["username"]
    settings = api(listener, "/api/v3/settings/library")
    root = os.environ.get("NEEDLE_MUSIC", "/data/music")
    if create:
        settings["library_roots"].append({"id": "music", "label": "Music", "path": root})
        api(listener, "/api/v3/settings/library", method="PUT",
            body={"settings": settings, "expected_policy_revision": settings["policy_revision"]})
        playlist = api(listener, "/api/v3/playlists", body={"name": "Evening records"})
        (fixture / "playlist").write_text(playlist["id"])
        apps = api(listener, "/api/v3/settings/connect-apps")
        apps["subsonic_enabled"] = True
        api(listener, "/api/v3/settings/connect-apps", method="PUT", body=apps)
        key = api(listener, "/api/v3/me/app-passwords", body={"name": "Pocket player"})["secret"]
        (fixture / "player").write_text(key)
    else:
        assert any(entry["path"] == root for entry in settings["library_roots"])
    assert api(listener, "/api/v3/playlists/" + (fixture / "playlist").read_text())["name"] == "Evening records"

    def scanned_tracks():
        return api(listener, "/api/v3/library/tracks")["items"]

    track = wait_for(scanned_tracks)[0]
    assert read(listener, "/api/v3/stream/local/" + track["id"], headers={"Range": "bytes=0-63"}) == (fixture / "track.wav").read_bytes()[:64]
    query = urlencode({"apiKey": (fixture / "player").read_text(), "c": "umbrel-ci", "v": "1.16.1", "f": "json"})
    player = session()
    assert api(player, "/subsonic/rest/ping.view?" + query)["subsonic-response"]["status"] == "ok"
    print("Library, playlist, audio range and independent player login verified.")


if sys.argv[1] == "fixture":
    write_track()
else:
    listen(sys.argv[1] == "create")
