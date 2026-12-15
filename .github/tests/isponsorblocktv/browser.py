"""Check the installed app on the HTTPS proxy. No TV account or real pairing code."""
import os
import sys
from playwright.sync_api import sync_playwright, expect

domain, stage = sys.argv[1:]
local = domain == "localhost"
base = "https://" + domain
url = "http://127.0.0.1:8080" if local else base + ":4111"
expect.set_options(timeout=12000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None)
    ctx = browser.new_context(base_url=url, viewport={"width": 1360, "height": 900}, locale="en-US")
    client = ctx.request
    if not local:
        for path in ("/", "/api/state", "/app.js"):
            assert client.get(path, max_redirects=0).status in (301, 302, 303, 307, 308, 401, 403)
        assert client.post(base + "/trpc/user.login", data={"password": sys.stdin.read()},
                           headers={"Origin": base}).ok
    errors = []
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("/")
    assert page.evaluate("window.isSecureContext")
    expect(page.locator("#pairing")).to_be_visible()
    assert client.post("/api/change", data={}).status == 403
    assert client.get("/data/config.json").status == 404
    assert client.get("/icon.svg").ok

    def button(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    def state():
        return client.get("/api/state").json()

    assert state()["service"] == "idle"
    page.fill("#code", "123")
    page.fill("#nickname", "Test")
    button("Link TV")
    expect(page.locator("#toast")).to_contain_text("12 digits")
    button("Skip rules")
    expect(page.get_by_role("switch")).to_have_count(10)
    if stage == "install":
        assert state()["skip_categories"] == ["sponsor"]
        page.check("#intro")
        page.fill("#minimum", "4")
        button("Save rules")
        expect(page.locator("#toast")).to_have_text("Skip rules saved.")
        button("Playback")
        page.uncheck("#mute_ads")
        button("Save settings")
        expect(page.locator("#toast")).to_have_text("Playback settings saved.")
        button("Channels")
        button("Add channel")
        page.fill("#field-name", "Local test")
        page.fill("#field-id", "UC" + "0" * 22)
        key = "test-key-" + "0" * 30
        page.fill("#field-key", key)
        page.click("#submit")
        expect(page.locator("#toast")).to_have_text("Channel added.")
        assert key not in str(state()) and state()["has_key"]
        button("Remove")
        page.click("#submit")
        expect(page.locator("#toast")).to_have_text("Exception removed.")
        assert not state()["has_key"]
    for width in (1360, 390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        for tab in ("TVs", "Skip rules", "Playback", "Channels"):
            button(tab)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if tab == "Skip rules":
                expect(page.locator("#intro")).to_be_checked()
                expect(page.locator("#minimum")).to_have_value("4")
            if tab == "Playback":
                expect(page.locator("#mute_ads")).not_to_be_checked()
    saved = state()
    assert saved["skip_categories"] == ["sponsor", "intro"] and saved["minimum_skip_length"] == 4
    assert saved["skip_ads"] and not saved["mute_ads"] and not saved["skip_count_tracking"]
    assert not errors, errors
    browser.close()
    print(stage, "passed authentication, browser, settings and privacy checks")
