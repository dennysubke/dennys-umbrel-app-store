"""Verify the TV and three independent phone browsers through Umbrel."""
import os
import re
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

origin = sys.argv[1]
address = urlsplit(origin)
errors = []
expect.set_options(timeout=15000)


def page(browser, width, height):
    tab = browser.new_page(base_url=origin, viewport={"width": width, "height": height})
    tab.on("pageerror", lambda exc: errors.append(str(exc)))
    tab.on("request", lambda r: errors.append(r.url) if urlsplit(r.url).netloc != address.netloc else None)
    return tab


with sync_playwright() as pw:
    options = {}
    if os.getenv("RUMPUS_BROWSER"):
        options["executable_path"] = os.environ["RUMPUS_BROWSER"]
    browser = pw.chromium.launch(**options)
    tv = page(browser, 1400, 850)
    tv.goto("/host")
    expect(tv.locator("#room-code")).to_have_text(re.compile("^[A-Z]{4}$"))
    code = tv.locator("#room-code").inner_text()
    expect(tv.locator("#join-url")).to_have_text(address.netloc + "/play")
    expect(tv.locator(".game-pick")).to_have_count(4)
    expect(tv.locator(".game-pick:enabled")).to_have_count(0)
    phones = []
    for index, name in enumerate(["Sam", "Jo", "Robin"]):
        phone = page(browser, 390, 844)
        phones.append(phone)
        phone.goto("/play")
        phone.locator("#code-input").fill(code.lower())
        if index == 1:
            phone.locator("#nick-input").fill("sam")
            phone.locator("#join-form button").click()
            expect(phone.locator("#join-error")).to_contain_text("taken")
        phone.locator("#nick-input").fill(name)
        phone.locator("#join-form button").click()
        expect(phone.locator("#me-tag")).to_contain_text(name)
        expect(tv.locator("#player-list li")).to_have_count(index + 1)
        if index == 1:
            expect(tv.locator(".game-pick:enabled")).to_have_count(3)

    expect(tv.locator(".game-pick:enabled")).to_have_count(4)
    for client in [tv, *phones]:
        client.wait_for_function("() => socket.io.engine.transport.name === 'websocket'", timeout=15000)
    tv.locator('[data-game-id="trivia"]').click()
    expect(tv.locator("ol.answers li")).to_have_count(4)
    for index, phone in enumerate(phones):
        expect(phone.locator(".prompt")).to_have_text(tv.locator(".prompt").inner_text())
        phone.locator(".vote-btn").nth(index).click()
    expect(tv.locator("ol.results .winner")).to_have_count(1)
    expect(tv.locator(".scored-list li")).to_have_count(3)
    tv.close()
    for phone in phones:
        expect(phone.locator("#game-view")).to_contain_text("Room closed")
    assert not errors, errors[:5]
    print("Verified anonymous join, nickname check, player counts, WebSockets, scoring and room closure.")
    browser.close()
