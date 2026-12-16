"""Use an isolated Immich server with a read-only key and the release's public fixtures."""
from hashlib import sha256
import json
from pathlib import Path
import secrets
import sys
import time

from playwright.sync_api import expect, sync_playwright

domain, stage, directory = sys.argv[1:]
origin = f"https://{domain}:22830"
dashboard = f"https://{domain}"
internal = "http://immich_server_1:2283"
owner, initial = sys.stdin.read().splitlines()


def seed(pw):
    root = Path(directory)
    source = pw.request.new_context(base_url="http://127.0.0.1:12283/api/")

    def call(method, route, **kwargs):
        result = source.fetch(route, method=method, timeout=60000, **kwargs)
        assert result.ok, (route, result.status)
        return result.json() if result.body() else None

    credentials = {"email": "test@example.org", "password": secrets.token_hex(24)}
    call("POST", "auth/admin-sign-up", data={**credentials, "name": "Album owner"})
    login = call("POST", "auth/login", data=credentials)
    auth = {"Authorization": "Bearer " + login["accessToken"]}
    key = call("POST", "api-keys", headers=auth, data={
        "name": "Immich Memories",
        "permissions": ["user.read", "asset.read", "asset.statistics", "asset.view", "asset.download",
                        "face.read", "person.read", "person.statistics", "album.read", "map.search"],
    })["secret"]
    pictures = [p for p in json.loads((root / "library.json").read_text())
                if p["kind"] == "photo" and p["tier"] == "film" and p["file"].startswith("north-")][:24]
    ids = []
    for picture in pictures:
        name, taken = picture["file"], picture["taken_utc"]
        photo = (root / name).read_bytes()
        assert sha256(photo).hexdigest() == picture["sha256"]
        result = call("POST", "assets", headers=auth, multipart={
            "fileCreatedAt": taken, "fileModifiedAt": taken,
            "assetData": {"name": name, "mimeType": "image/jpeg", "buffer": photo},
        })
        ids.append(result["id"])
    assert len(set(ids)) == 24
    album = call("POST", "albums", headers=auth, data={"albumName": "Nordic summer"})
    call("PUT", f"albums/{album['id']}/assets", headers=auth, data={"ids": ids})
    for _ in range(90):
        queues = call("GET", "queues", headers=auth)
        if all(not (q["statistics"]["active"] or q["statistics"]["waiting"]) for q in queues):
            break
        time.sleep(2)
    source.dispose()
    return key


with sync_playwright() as pw:
    key = seed(pw) if stage == "install" else None
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for route in ("/", "/api/v1/connection", "/api/v1/albums"):
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": owner},
                    headers={"Origin": dashboard}).ok
    assert api.get("/api/v1/connection").status == 401
    assert api.get("/health/live").json()["status"] == "alive"
    page = context.new_page()
    page.goto("/")
    page.get_by_label("Username").fill("admin")
    page.get_by_label("Password").fill(initial)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url("**/app/create")
    assert any(c["name"] == "session" and c["secure"] and c["httpOnly"]
               for c in context.cookies(origin))
    print("Both logins and HTTPS verified")
    page.goto("/app/settings")
    url = page.get_by_label("Immich Server URL", exact=True)
    secret = page.get_by_label("API Key", exact=True).first
    expect(secret).to_have_value("")
    if key:
        url.fill(internal)
        secret.fill(key)
    else:
        expect(url).to_have_value(internal)
    page.get_by_role("button", name="Test Connection", exact=True).click()
    expect(page.get_by_text("Connected as: Album owner")).to_be_visible(timeout=30000)
    if key:
        page.get_by_role("button", name="Save Config", exact=True).click()
        expect(page.get_by_text("Saved to the database", exact=True)).to_be_visible(timeout=15000)
        expect(secret).to_have_value("")
        assert key not in api.get("/api/v1/settings").text()
    assert api.get("/api/v1/connection").json() == {"url": internal, "has_key": True}
    albums = api.get("/api/v1/albums").json()
    assert any(a["name"] == "Nordic summer" and a["asset_count"] == 24 for a in albums)
    print("Immich returned the 24-photo album after", stage)
    browser.close()
