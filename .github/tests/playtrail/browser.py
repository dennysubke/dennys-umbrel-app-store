"""Use synthetic listens and disposable credentials on a fresh Umbrel."""
from io import BytesIO
from pathlib import Path
import json
import os
import secrets
import sqlite3
import sys
import time
import zipfile

from playwright.sync_api import sync_playwright

origin = f"https://{sys.argv[1]}:4110"
first = sys.argv[2] == "install"
fixture = Path(os.environ["RUNNER_TEMP"]) / "playtrail"
password = sys.stdin.read().strip()
headers = {"X-Playtrail": "1"}
listenbrainz = "/apis/listenbrainz/1"
song = "Midnight Ferry"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    page = browser.new_page(base_url=origin)
    page.set_default_timeout(15000)
    anon = pw.request.new_context(base_url=origin)
    assert anon.get("/healthz").ok
    assert anon.get("/api/v1/history").status == 401
    assert anon.get("/api/v1/tokens").status == 401
    assert not anon.get(listenbrainz + "/validate-token").json()["valid"]
    page.goto("/")
    page.locator("#login input[name=password]").wait_for()
    if first:
        assert page.locator("#login input[name=username]").count() == 0
    else:
        page.locator("#login input[name=username]").fill("admin")
    page.locator("#login input[name=password]").fill(password)
    page.locator("#login button[type=submit]").click()
    page.locator("#app").wait_for()
    assert any(c["name"] == "playtrail_session" and c["secure"] and c["httpOnly"]
               for c in page.context.cookies())
    api = page.request
    me = api.get("/api/v1/me").json()
    assert me["admin"] and me["gate"] and not me["updates"]
    print("Signed in through Umbrel HTTPS", me["version"], flush=True)
    if first:
        result = api.post("/api/v1/tokens", headers=headers, data={"label": "Navidrome"})
        assert result.ok
        (fixture / "key").write_text(result.json()["token"])
        (fixture / "guest").write_text(secrets.token_hex(18))
    key = (fixture / "key").read_text()
    player = pw.request.new_context(base_url=origin, extra_http_headers={"Authorization": "Token " + key})
    info = player.get(listenbrainz + "/validate-token").json()
    assert info["valid"] and info["user_name"] == "admin"
    if first:
        submit = listenbrainz + "/submit-listens"
        data = {"listen_type": "single", "payload": [{
            "listened_at": int(time.time()) - 300,
            "track_metadata": {"artist_name": "Harbour Lights", "release_name": "North Sea", "track_name": song}
        }]}
        assert anon.post(submit, data=data).status == 401
        for _ in range(2):
            assert player.post(submit, data=data).ok
    history = api.get("/api/v1/history").json()
    assert history["total"] == 1 and history["items"][0]["title"] == song
    page.goto("/history")
    page.locator("#view").get_by_text(song, exact=True).first.wait_for()
    guest = (fixture / "guest").read_text()
    if first:
        assert api.post("/api/v1/users", headers=headers, data={"name": "guest", "password": guest}).ok
    other = pw.request.new_context(base_url=origin, extra_http_headers=headers)
    assert other.post("/api/v1/login", data={"username": "guest", "password": guest}).ok
    assert other.get("/api/v1/history").json()["total"] == 0
    assert other.get("/api/v1/tokens").json() == []
    print("Verified API key, duplicate handling, history and separate accounts", flush=True)

    backup = api.post("/api/v1/export", headers=headers)
    assert backup.ok
    with zipfile.ZipFile(BytesIO(backup.body())) as archive:
        assert archive.testzip() is None
        assert json.loads(archive.read("manifest.json"))["app"] == "playtrail"
        db = fixture / "backup.db"
        db.write_bytes(archive.read("playtrail.db"))
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT COUNT(*) FROM listens").fetchone() == (1,)
        for table in ("tokens", "sessions", "users"):
            assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone() == (0,)
    connection.close()
    if not first:
        token_id = api.get("/api/v1/tokens").json()[0]["id"]
        assert api.delete(f"/api/v1/tokens/{token_id}", headers=headers).ok
        assert not player.get(listenbrainz + "/validate-token").json()["valid"]
    print("Verified backup contents", sys.argv[2], flush=True)
    browser.close()
