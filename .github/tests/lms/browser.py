"""Check the first-run UI and stream a silent test file without an Umbrel cookie."""
import hashlib
from pathlib import Path
import re
import sys
import time

from playwright.sync_api import expect, sync_playwright

domain, phase, fixture = sys.argv[1:]
owner, password = sys.stdin.read().splitlines()
dashboard = f"https://{domain}"
origin = dashboard + ":5082"
first = phase == "install"
expect.set_options(timeout=30000)
params = {"v": "1.16.0", "c": "UmbrelTest", "f": "json"}

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    player = pw.request.new_context(base_url=origin)

    def api(command, **fields):
        response = player.post("/rest/" + command + ".view", form={**params, **fields}, max_redirects=0)
        assert response.status == 200, (command, response.status)
        return response.json()["subsonic-response"]

    for route in ["/", "/admin/libraries", "/settings/subsonic", "/releases", "/restored"]:
        response = player.get(route, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], route
    assert api("getOpenSubsonicExtensions")["serverVersion"] == "3.84.0"
    assert api("getMusicFolders")["status"] == "failed"
    assert context.request.post(dashboard + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": dashboard}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open LMS", exact=True).click()
    page.wait_for_url(origin + "/")
    assert page.evaluate("window.isSecureContext && location.origin") == origin

    def button(name):
        page.get_by_role("button", name=name, exact=True).click()

    def menu(name):
        page.locator("#navbarUserDropdown").click()
        page.get_by_text(name, exact=True).filter(visible=True).first.click()

    def credentials():
        page.locator('input[type="text"]:visible').first.fill("listener")
        page.locator('input[type="password"]:visible').first.fill(password)

    if first:
        expect(page.get_by_text("Create administrator account", exact=True)).to_be_visible()
        credentials()
        page.locator('input[type="password"]:visible').nth(1).fill(password)
        button("Create")
        expect(page.get_by_text("Please refresh to continue", exact=False)).to_be_visible()
        page.reload(wait_until="domcontentloaded")

    expect(page.get_by_text("Welcome!", exact=True)).to_be_visible()
    credentials()
    button("Log in")
    expect(page.locator("#navbarUserDropdown")).to_be_visible()
    menu("Libraries")
    if first:
        button("Add")
        page.get_by_label("Library name", exact=True).fill("Music")
        page.get_by_label("Root directory", exact=True).fill("/music")
        button("Create")
    expect(page.get_by_text("/music", exact=True)).to_be_visible()
    menu("Subsonic API")
    key_field = page.locator('input[readonly]:visible')
    if first:
        button("Generate")
    expect(key_field).to_have_value(re.compile(r".+"))
    key = key_field.input_value()
    fingerprint = hashlib.sha256(key.encode()).hexdigest()
    stored = Path(fixture, "key-fingerprint")
    if first:
        stored.write_text(fingerprint)
        menu("Scanner")
        button("Scan now")
    else:
        assert stored.read_text() == fingerprint
    assert api("ping", apiKey=key)["status"] == "ok"
    assert api("ping", u="listener", p=key)["status"] == "ok"
    for _ in range(60):
        result = api("search3", apiKey=key, query="Harbor Signal")
        songs = result.get("searchResult3", {}).get("song", [])
        if songs:
            break
        time.sleep(1)
    assert len(songs) == 1 and songs[0]["title"] == "Harbor Signal"
    track = songs[0]["id"]
    url = "/rest/stream.view"
    audio = player.post(url, form={**params, "id": track, "apiKey": key, "format": "raw"})
    assert audio.ok and audio.body() == Path(fixture, "silent.wav").read_bytes()
    converted = player.post(url, form={**params, "id": track, "apiKey": key, "format": "mp3"})
    assert converted.ok and len(converted.body()) > 1000 and not converted.body().startswith(b"RIFF")
    if first:
        assert api("star", id=track, apiKey=key)["status"] == "ok"
    assert api("getSong", id=track, apiKey=key)["song"]["starred"]
    print(phase, "LMS login, library scan, API key, streaming, transcoding and favorite verified")
    player.dispose()
    browser.close()
