"""Exercise the released UI, local video streaming and saved data through Umbrel."""
import os
import sys
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import expect, sync_playwright

domain, stage = sys.argv[1:]
local = domain == "localhost"
dashboard = "https://" + domain
origin = "http://127.0.0.1:3001" if local else dashboard + ":18283"
folder = str(Path("demo/library").resolve()) if local else "/library"
expect.set_options(timeout=25000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("TEST_CHROME") if local else None)
    ctx = browser.new_context(base_url=origin, viewport={"width": 1440, "height": 900})
    client = ctx.request
    if not local:
        for path in ["/", "/api/feed", "/api/health", "/api/playlists"]:
            assert client.get(path, max_redirects=0).status in (301, 302, 303, 307, 308, 401, 403), path
        assert client.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read()},
                           headers={"Origin": dashboard}).ok

    health = client.get("/api/health").json()
    assert health["status"] == "ok" and health["database"] == "sqlite" and health["app"] == "ytzero"
    assert health["background_tasks"]
    print(stage, health["version"], health["commit"])
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("/", wait_until="domcontentloaded")
    if stage == "install":
        expect(page.get_by_text("Import from Google Takeout", exact=True).first).to_be_visible()
        assert client.get("/api/feed").json()["videos"] == []
        assert client.post("/api/playlists", data={"name": "Weekend watch"}).ok
        assert client.post("/api/tags", data={"name": "Projects", "color": "#0a5fff"}).ok
    else:
        playlist, = client.get("/api/playlists").json()["playlists"]
        assert playlist["name"] == "Weekend watch"
        assert any(t["name"] == "Projects" for t in client.get("/api/tags").json()["tags"])
        url = f"/api/playlists/{playlist['id']}"
        if stage == "scan":
            page.get_by_text("Add channels", exact=True).first.click()
            page.get_by_text("Create local channel", exact=True).first.click()
            dialog = page.get_by_role("dialog")
            dialog.locator("input").nth(0).fill(folder)
            dialog.locator("input").nth(1).fill("Umbrel films")
            with page.expect_response(lambda r: r.url.endswith("/api/local-channels") and
                                      r.request.method == "POST") as result:
                dialog.get_by_text("Create and scan", exact=True).click()
            assert result.value.status == 201
            video, = client.get("/api/feed").json()["videos"]
            assert video["local_source"] and video["title"] == "Harbour trip"
            assert client.post(url + "/videos", data={"video_id": video["video_id"]}).ok
            page.goto("/", wait_until="domcontentloaded")
            page.get_by_text("Harbour trip", exact=True).first.click()
        else:
            assert playlist["video_count"] == 1
            expect(page.get_by_text("Weekend watch", exact=True).first).to_be_visible()
            page.get_by_text("Weekend watch", exact=True).first.click()
            page.get_by_text("Harbour trip", exact=True).first.click()

        video, = client.get(url).json()["videos"]
        assert video["title"] == "Harbour trip" and video["channel_title"] == "Umbrel films"
        media = "/api/local-videos/" + quote(video["video_id"], safe="") + "/media"
        part = client.get(media, headers={"Range": "bytes=0-63"})
        assert part.status == 206 and part.headers["content-range"].startswith("bytes 0-63/")
        assert len(part.body()) == 64 and part.body().startswith(bytes.fromhex("1a45dfa3"))
        page.wait_for_function("() => [...document.querySelectorAll('video')].some(v => "
                               "v.readyState >= 2 && v.videoWidth === 480 && v.duration >= 3)")
        page.locator("video").first.evaluate("v => { v.muted = true; v.currentTime = 0.4; return v.play() }")
        page.wait_for_function("() => document.querySelector('video').currentTime > 0.7")
        print("Read-only library, playlist and browser playback passed")
    assert not errors, errors
    browser.close()
