"""Play from two independent browsers through the same Umbrel address."""
import os
import re
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

origin = sys.argv[1]
address = urlsplit(origin)
expect.set_options(timeout=60000)
errors = []
traffic = []


def socket(ws):
    url = urlsplit(ws.url)
    if url.netloc != address.netloc or url.scheme != address.scheme.replace("http", "ws"):
        errors.append("Unexpected game host or protocol")
    if url.path.endswith("/play"):
        ws.on("framereceived", lambda data: traffic.append(url.path) if isinstance(data, bytes) and len(traffic) < 5000 else None)


def client(browser):
    page = browser.new_page(base_url=origin, viewport={"width": 1080, "height": 640}, locale="en-US")
    page.on("pageerror", lambda exc: errors.append(str(exc)[:160]))
    page.on("websocket", socket)
    page.on("request", lambda r: errors.append(urlsplit(r.url).netloc)
            if r.url.startswith(("http:", "https:")) and urlsplit(r.url).netloc != address.netloc else None)
    page.on("console", lambda m: errors.append(m.text[:100]) if "failed to load. Details:" in m.text else None)
    return page


def lobby(page, name):
    page.goto("/", wait_until="domcontentloaded")
    expect(page.locator("#splash-options:not(.loading)")).to_be_visible()
    expect(page.locator("#server-list li")).to_have_count(3)
    page.locator("#username-input").fill(name)


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("SUROI_BROWSER"), args=[
        "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist",
        "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
        "--disable-backgrounding-occluded-windows",
    ])
    leader = client(browser)
    guest = client(browser)
    lobby(leader, "Robin")
    lobby(guest, "Scout")
    leader.locator("#btn-create-team").click()
    field = leader.locator("#create-team-url-field")
    expect(field).to_have_value(re.compile(re.escape(origin) + r"/\?region=duo#[a-z0-9]{4}$"))
    guest.goto(field.input_value(), wait_until="domcontentloaded")
    for p in [leader, guest]:
        expect(p.locator(".create-team-player-name")).to_have_text(["Robin", "Scout"])
    print("Both players joined the invited team.", flush=True)
    for p in [guest, leader]:
        p.locator("#btn-start-game").click()
    for p in [guest, leader]:
        expect(p.locator("#game-canvas")).to_be_visible()
        expect(p.locator("#ui-players-alive")).to_have_text("2")
    assert leader.request.get("/duo/api/serverInfo").json()["playerCount"] == 2
    assert len(traffic) >= 2 and set(traffic) == {"/duo/game/1/play"}, set(traffic)
    assert not errors, errors[:5]
    print("Verified a live match with two players and binary game traffic.")
    browser.close()
