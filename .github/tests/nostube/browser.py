"""Use an isolated channel, its own Nostr relay and a disposable WebM clip."""
import hashlib
import os
import re
import secrets
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

origin = os.environ["TEST_ORIGIN"]
fixture = Path(os.environ["NOSTUBE_FIXTURE"])
dashboard = "https://" + urlsplit(origin).hostname
setup = sys.argv[1] == "setup"
first_token = (fixture / "token").read_text().strip()
clip = fixture / "clip.webm"
title = "Umbrel relay test"
channel = "Private screening room"
expect.set_options(timeout=30000)


def exercise(page, client):
    health = client.get("/api/health").json()
    assert health["ok"] and health["revision"] == "3ca25470984bfeab0b971ecae65c424493d4e18e"
    assert client.get("/api/admin/config").status == 401
    assert client.get("/embed.html").ok
    config = client.get("/api/config").json()
    assert config["origin"] == origin and config["reach"] == "private"
    assert config["videoSources"] == [origin.replace("https:", "wss:")]
    assert config["mirror"] == {"blossom": [], "relays": []}
    page.goto("/admin")
    assert page.evaluate("window.isSecureContext")
    if setup:
        page.wait_for_url("**/admin/setup")
        assert "app password shown by Umbrel" in page.locator("body").inner_text()
        password = secrets.token_hex(18)
        (fixture / "studio").write_text(password)
        page.fill("[name=token]", first_token)
        page.fill("[name=password2]", password)
    else:
        page.wait_for_url("**/admin/login")
        password = (fixture / "studio").read_text()
    page.fill("[name=password]", password)
    page.locator("form button").first.click()
    page.wait_for_url("**/studio/**")
    assert any(c["name"] == "nostube_studio" and c["httpOnly"] and c["secure"]
               for c in page.context.cookies())
    if setup:
        print("Opening the channel wizard")
        page.get_by_role("button", name=re.compile("Channel identity")).click()
        nxt = page.get_by_role("button", name="Next", exact=True)
        nxt.click()
        expect(page.get_by_role("button", name=re.compile("^Private"))).to_have_attribute("aria-pressed", "true")
        expect(page.get_by_role("button", name=re.compile("^Public"))).to_be_disabled()
        nxt.click()
        page.fill("#title", channel)
        nxt.click()
        page.get_by_role("button", name="Finish", exact=True).click()
        page.get_by_role("link", name="Upload", exact=True).first.wait_for(timeout=90000)
        assert client.get("/api/health").json()["boot"] != health["boot"]
        print("Uploading to Blossom and publishing on the local relay")
        page.goto("/studio/#/upload")
        page.locator("#file").set_input_files(clip)
        page.fill("#video-title", title)
        page.get_by_role("button", name="Upload and publish").click()
        link = page.get_by_role("link", name="View on the site")
        expect(link).to_be_visible(timeout=60000)
        address = link.get_attribute("href")
        assert address.startswith(origin + "/v/")
        (fixture / "link").write_text(address)

    current = client.get("/api/admin/config").json()["config"]
    assert current["title"] == channel and len(current["creators"]) == 1
    assert current["creators"] == current["allowedWriters"]
    stats = client.get("/api/admin/stats").json()
    assert stats["blossom"]["files"] >= 2
    assert any(row["kind"] == 34235 for row in stats["relay"]["eventsByKind"])
    digest = hashlib.sha256(clip.read_bytes()).hexdigest()
    media = client.get("/" + digest + ".webm", headers={"Range": "bytes=0-63"})
    assert media.status == 206 and media.body() == clip.read_bytes()[:64]
    print("Checking the channel and player")
    page.goto("/")
    expect(page.get_by_text(title, exact=True).first).to_be_visible()
    page.goto((fixture / "link").read_text())
    expect(page.get_by_text(title, exact=True).first).to_be_visible()
    video = page.locator("video").first
    video.wait_for(state="attached")
    assert video.evaluate("""async v => {
        v.muted = true
        const progress = new Promise(resolve => {
            v.addEventListener("timeupdate", () => { if (v.currentTime > 0.1) resolve(true) })
            setTimeout(() => resolve(false), 15000)
        })
        v.play().catch(() => {})
        return progress
    }""")
    feed = client.get("/feed.xml")
    assert feed.ok and title in feed.text()
    print("Verified local playback, byte ranges, signed video and feed.")


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 900})
    client = context.request
    assert client.get("/", max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    assert client.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read()},
                       headers={"Origin": dashboard}).ok
    page = context.new_page()
    page.set_default_timeout(30000)
    try:
        exercise(page, client)
    except Exception:
        # Keep setup fields, tokens, cookies and key material out of CI logs.
        if page.url in (origin + "/studio/#/upload", origin + "/studio/"):
            print(page.locator("body").inner_text()[-800:])
        raise
    finally:
        browser.close()
