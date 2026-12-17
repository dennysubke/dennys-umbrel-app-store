"""Use the real Umbrel HTTPS route for the owner and a separate guest."""
import json
from pathlib import Path
import secrets
import sys
import time

from playwright.sync_api import expect, sync_playwright


domain, folder, phase = sys.argv[1:]
origin = f"https://{domain}:18490"
fixture = Path(folder)
initial = json.loads((fixture / "details.json").read_text())["credentials"]["password"]
state = fixture / "state.json"


def check(response, status=200):
    assert response.status == status, (response.url, response.status, status)
    return response


def first_item(api, kind):
    for _ in range(60):
        rows = check(api.get(f"/api/{kind}?sort=updated_at%20desc")).json()[kind]
        if rows and rows[0]["available"] and rows[0]["info"]:
            return rows[0]
        time.sleep(2)
    raise RuntimeError(f"No uploaded {kind} in the library")


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    owner = browser.new_context(base_url=origin)
    api = owner.request
    guest = pw.request.new_context(base_url=origin)
    check(guest.get("/api/videos/public?sort=updated_at%20desc"), 401)
    check(guest.get("/api/images/public"), 401)
    for endpoint in ("upload/public", "uploadChunked/public", "upload/image/public"):
        check(guest.post("/api/" + endpoint), 401)
    config = check(guest.get("/api/config")).json()
    assert not any(config[k] for k in ("allow_public_upload", "allow_public_folder_selection", "allow_public_game_tag"))
    assert config["transcoding_enabled"] and not config["demo_mode"]
    print("Guest library and upload checks passed")

    if phase == "upload":
        saved = {"account": secrets.token_hex(24), "watch": secrets.token_hex(12)}
        password = initial
    else:
        saved = json.loads(state.read_text())
        check(guest.post("/api/login", data={"username": "admin", "password": initial}), 401)
        password = saved["account"]

    page = owner.new_page()
    page.goto("/login", wait_until="domcontentloaded")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(password)
    with page.expect_response(lambda r: r.url == origin + "/api/login") as login:
        page.get_by_role("button", name="Sign in", exact=True).click()
    assert login.value.status == 200
    expect(page.locator("#password")).to_be_hidden(timeout=30000)
    check(api.get("/api/images"))
    assert any(c["secure"] and c["httpOnly"] for c in owner.cookies())
    print("Fireshare sign-in passed over trusted HTTPS")

    if phase == "upload":
        for path, name, mime in (("/api/upload", "clip.mp4", "video/mp4"),
                                 ("/api/upload/image", "coast.png", "image/png")):
            check(api.post(path, multipart={"file": {
                "name": name, "mimeType": mime, "buffer": (fixture / name).read_bytes()
            }}), 201)
        print("Video and photo uploads accepted")

    video = first_item(api, "videos")
    photo = first_item(api, "images")
    vid, pic = video["video_id"], photo["image_id"]
    assert video["info"]["private"] and photo["info"]["private"]
    check(guest.get(f"/api/image/original?id={pic}"), 401)
    assert check(api.get(f"/api/image/original?id={pic}")).body() == (fixture / "coast.png").read_bytes()
    if phase == "upload":
        saved.update(video=vid, image=pic)
        check(api.put(f"/api/video/details/{vid}", data={"password": saved["watch"]}), 201)
        check(api.post("/api/account/password", data={
            "current_password": initial, "new_password": saved["account"]
        }))
        state.write_text(json.dumps(saved))
    else:
        assert (vid, pic) == (saved["video"], saved["image"])

    check(guest.get(f"/w/{vid}"))
    media = f"/_content/video/{vid}.mp4"
    check(guest.get(media), 403)
    check(guest.post(f"/api/video/{vid}/unlock", data={"password": saved["watch"]}))
    partial = check(guest.get(media, headers={"Range": "bytes=0-63"}), 206)
    assert partial.body() == (fixture / "clip.mp4").read_bytes()[:64]
    print(f"{phase} passed, including a guest unlock and a byte-range playback request")
    browser.close()
