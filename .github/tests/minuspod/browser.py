"""Use the HTTPS app origin and a separate, signed-out podcast client."""
import hashlib
from pathlib import Path
import sys
import time
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright


domain, phase, folder = sys.argv[1:]
origin = f"https://{domain}:28388"
token, password = (sys.stdin.readline().strip() for _ in range(2))
fixture = Path(folder)
sample = (fixture / "sample.mp3").read_bytes()
assert len(sample) > 1024
expect.set_options(timeout=45000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin)
    api = context.request
    player = pw.request.new_context(base_url=origin, user_agent="Umbrel podcast check")
    health = api.get("/api/v1/health", max_redirects=0).json()
    assert health["status"] == "healthy" and health["checks"]["storage"] and health["checks"]["database"]
    auth = api.get("/api/v1/auth/status").json()
    assert not auth["authenticated"]
    page = context.new_page()
    page.set_default_timeout(45000)
    assert page.goto("/ui/", wait_until="domcontentloaded").ok
    button = lambda name: page.get_by_role("button", name=name, exact=True)

    if phase == "install":
        assert auth["setupRequired"] and auth["setupAccess"] == "token"
        assert api.get("/api/v1/feeds").status == 503
        assert api.put("/api/v1/auth/password", data={"newPassword": password}).status == 403
        page.locator("#setupToken").fill(token)
        page.locator("#newPassword").fill(password)
        page.locator("#confirmPassword").fill(password)
        button("Set password").click()
        button("Continue").click()
        page.locator('input[name="feed-access"][value="local"]').check()
        expect(page.locator("#setupFeedAddress")).to_have_value(origin)
        button("Save and continue").click()
        expect(page.get_by_role("textbox", name="Encryption key")).to_be_visible()
        page.get_by_role("checkbox", name="I saved this key").check()
        button("Continue").click()
        with page.expect_response("**/api/v1/setup/complete") as done:
            button("Finish").click()
        assert done.value.ok
        print("First-run token, new password, local feed address and key confirmation passed")
    else:
        assert auth["passwordSet"] and not auth["setupRequired"]
        page.locator("#password").fill(password)
        with page.expect_response("**/api/v1/auth/login") as login:
            button("Sign In").click()
        assert login.value.ok
        print("Browser sign-in after restart passed")

    assert api.get("/api/v1/auth/status").json()["authenticated"]
    assert player.get("/api/v1/feeds", max_redirects=0).status == 401
    settings = api.get("/api/v1/settings").json()
    assert settings["llmProvider"]["value"] == "none"
    assert settings["feedAuthEnabled"]["value"] is True
    assert settings["whisperModel"]["value"] == "tiny"
    assert settings["whisperLanguage"]["value"] == "auto"
    state = api.get("/api/v1/setup/state").json()
    assert state["complete"] and state["baseUrl"]["value"] == origin
    assert state["encryptionKey"]["backupAcknowledged"]
    csrf = next(c for c in context.cookies() if c["name"] == "minuspod_csrf")
    assert csrf["secure"]
    headers = {"X-CSRF-Token": csrf["value"], "Origin": origin}
    feed_path = "/api/v1/feeds/umbrel-radio"
    if phase == "install":
        result = api.post("/api/v1/feeds", headers=headers, data={
            "feedType": "local", "slug": "umbrel-radio", "title": "Umbrel Radio",
        })
        assert result.status == 201, result.status
        result = api.post(feed_path + "/episodes", headers=headers, multipart={
            "title": "Test tone", "audio": {"name": "tone.mp3", "mimeType": "audio/mpeg", "buffer": sample},
        })
        assert result.status == 201 and not result.json()["queued"], result.status

    url = api.get(feed_path).json()["feedUrl"]
    assert url.startswith(origin + "/umbrel-radio?key=")
    fingerprint = hashlib.sha256(url.encode()).hexdigest()
    marker = fixture / "subscription"
    if phase == "install":
        marker.write_text(fingerprint)
    assert marker.read_text() == fingerprint
    assert player.get("/umbrel-radio", max_redirects=0).status == 401
    assert player.get("/umbrel-radio?key=wrong", max_redirects=0).status == 401
    # The feed map and rendered RSS can be refreshed by a different worker.
    for attempt in range(20):
        rss = player.get(url, max_redirects=0)
        if rss.status == 200:
            root = ElementTree.fromstring(rss.body())
            enclosure = root.find("./channel/item/enclosure")
            if enclosure is not None:
                break
        time.sleep(1)
    else:
        raise AssertionError(f"Local RSS did not acquire an episode, HTTP {rss.status}")
    assert root.findtext("./channel/title") == "Umbrel Radio"
    audio = urlsplit(enclosure.get("url"))
    assert f"{audio.scheme}://{audio.netloc}" == origin and audio.path.startswith("/episodes/umbrel-radio/")
    assert parse_qs(audio.query)["key"] == parse_qs(urlsplit(url).query)["key"]
    assert player.head(audio.path, max_redirects=0).status == 401
    # HEAD tests the player's URL without scheduling a speech model download.
    probe = player.head(audio.geturl(), max_redirects=0)
    assert probe.ok and probe.headers["content-type"].startswith("audio/mpeg"), probe.status
    original = api.get(feed_path + "/episodes/s01e01/original.mp3")
    assert original.ok and original.body() == sample
    print("Private RSS, credential checks and MP3 round trip passed on", phase)
    player.dispose()
    browser.close()
