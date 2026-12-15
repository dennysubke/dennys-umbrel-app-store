"""Exercise Tunarr through Umbrel HTTPS and a separate, signed-out player."""
import base64
import ssl
import sys
import time
import uuid
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright

domain, stage, directory = sys.argv[1:]
dashboard = "https://" + domain
origin = dashboard + ":8009"
owner = sys.stdin.read()
folder = Path(directory)
saved = folder / "first-playlist"
expect.set_options(timeout=40000)


def create_channel(api):
    source = api.post("/api/media-sources", data={
        "name": "Local", "type": "local", "paths": ["/media"],
        "mediaType": "other_videos", "pathReplacements": [],
    })
    assert source.status == 201, source.status
    for _ in range(60):
        lib = api.get("/api/media-sources").json()[0]["libraries"][0]
        entries = api.get(f'/api/media-libraries/{lib["id"]}/programs').json()["result"]
        if entries:
            break
        time.sleep(2)
    assert len(entries) == 1 and entries[0]["program"]["title"] == "Signal"
    item = entries[0]
    profile = api.get("/api/transcode_configs").json()[0]["id"]
    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
    icon = api.post("/api/upload/image", multipart={
        "image": {"name": "icon.png", "mimeType": "image/png", "buffer": png},
    }).json()["fileUrl"]
    assert icon.startswith(origin + "/images/uploads/")
    channel = {
        "disableFillerOverlay": False, "duration": 0, "groupTitle": "Studio",
        "guideMinimumDuration": 0, "icon": {"path": icon}, "id": str(uuid.uuid4()),
        "name": "Test Station", "number": 7, "offline": {"mode": "pic"},
        "startTime": int(time.time() * 1000), "stealth": False, "streamMode": "hls",
        "transcodeConfigId": profile, "subtitlesEnabled": False,
    }
    created = api.post("/api/channels", data={"type": "new", "channel": channel})
    assert created.status == 201, created.status
    line = {"type": "content", "duration": item["duration"], "id": item["id"]}
    changed = api.post("/api/channels/" + created.json()["id"] + "/programming",
                       data={"type": "manual", "lineup": [line] * 6})
    assert changed.ok and changed.json()["totalPrograms"] == 6
    assert api.post("/api/xmltv/refresh").ok
    print("Scanned local video and programmed a live channel")


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    player = browser.new_context(base_url=origin).request
    for route in ["/web/", "/api/version", "/api/media-sources", "/player-links",
                  "/api/channels.m3u", "/api/xmltv.xml", "/lineup.json"]:
        assert player.get(route, max_redirects=0).status in (301, 302, 303, 307, 308, 401, 403), route
    editor = browser.new_context(base_url=origin, locale="en-US", timezone_id="UTC")
    api = editor.request
    assert api.post(dashboard + "/trpc/user.login", data={"password": owner},
                    headers={"Origin": dashboard}).ok
    version = api.get("/api/version", max_redirects=0)
    assert version.ok and "application/json" in version.headers.get("content-type", ""), version.status
    assert version.json()["tunarr"] == "2026.12.0"
    if stage == "install":
        create_channel(api)
    channels = api.get("/api/channels").json()
    assert len(channels) == 1 and channels[0]["name"] == "Test Station"
    page = editor.new_page()
    page.goto("/web/channels", wait_until="domcontentloaded")
    expect(page.locator("body")).to_contain_text("Test Station")
    page.goto("/player-links")
    playlist = page.locator("#playlist").input_value()
    guide = page.locator("#guide").input_value()
    assert playlist.startswith(origin + "/iptv/") and playlist.endswith("/api/channels.m3u")
    root = playlist.removesuffix("/api/channels.m3u")
    assert guide == root + "/api/xmltv.xml"
    if stage == "install":
        saved.write_text(playlist)
    elif stage == "restart":
        assert playlist == saved.read_text()
    else:
        assert playlist != saved.read_text()
        assert player.get(saved.read_text(), max_redirects=0).status == 404
        print("Old player links invalidated")
    assert player.get(root + "/api/media-sources", max_redirects=0).status == 404
    assert player.delete(playlist, max_redirects=0).status == 405
    listing = player.get(playlist, max_redirects=0).text()
    assert listing.startswith("#EXTM3U") and guide in listing and "Test Station" in listing
    stream = next(line for line in listing.splitlines() if line.startswith("https://"))
    assert stream.startswith(root + "/stream/channels/" + channels[0]["id"])
    icon = root + "/images/uploads/" + channels[0]["icon"]["path"].split("/")[-1]
    assert icon in listing and player.get(icon).body().startswith(b"\x89PNG")
    assert player.get(root + "/images/tunarr.png").body().startswith(b"\x89PNG")
    for _ in range(30):
        response = player.get(guide, max_redirects=0)
        if response.ok and "Test Station" in response.text() and "Signal" in response.text():
            break
        time.sleep(2)
    assert ElementTree.fromstring(response.body()).find("programme/title[.='Signal']") is not None
    if stage == "install":
        tls = ssl.create_default_context(cafile=str(folder / "ca.crt"))
        with urlopen(stream, context=tls, timeout=90) as transport:
            assert transport.status == 200 and transport.headers.get_content_type() == "video/mp2t"
            data = transport.read(188 * 128)
            assert len(data) == 188 * 128 and all(b == 0x47 for b in data[::188])
        print("Received valid MPEG-TS packets without a browser session")
    print("Channel, playlist, private routes and guide verified after", stage)
    browser.close()
