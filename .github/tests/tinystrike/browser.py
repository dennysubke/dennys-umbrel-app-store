"""Start a mixed match through the regular UI on the disposable Umbrel host."""
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

origin = sys.argv[1]
address = urlsplit(origin)
errors = []
sockets = []


def check_request(request):
    url = urlsplit(request.url)
    if url.scheme in ("http", "https") and url.netloc != address.netloc:
        errors.append("Unexpected remote client dependency")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=[
        "--enable-unsafe-swiftshader", "--use-angle=swiftshader",
        "--ignore-gpu-blocklist", "--disable-gpu-watchdog",
    ])
    page = browser.new_page(viewport={"width": 1080, "height": 640})
    page.set_default_timeout(180_000)
    page.on("pageerror", lambda exc: errors.append(str(exc)[:160]))
    page.on("request", check_request)
    page.on("websocket", lambda socket: sockets.append(socket.url))
    page.goto(origin, wait_until="domcontentloaded")
    page.locator("#loading-screen").wait_for(state="detached")
    assert page.locator("#hud-map-picker [data-map-id]").count() == 5
    print("All five maps are available in Chromium.", flush=True)
    page.locator("#hud-online-open").click()
    page.locator("#mp-create").click()
    page.locator("#mp-start").wait_for()
    assert "HUMANS + BOTS" in page.locator("#mp-code").inner_text()
    assert "wss://" + address.netloc + "/ws" in sockets
    print("Joined the local room through WSS.", flush=True)
    page.locator("#mp-start").click()
    page.wait_for_function("""() => {
      const game = window.__game
      return game.multiplayer.active && ['freeze','live'].includes(game.state.phase)
        && game.renderer.info.render.calls > 0 && !game.renderer.getContext().isContextLost()
    }""")
    page.locator("#hud-game").wait_for(state="visible")
    assert not errors, errors[:3]
    print("Chromium started and rendered a mixed match.")
    browser.close()
