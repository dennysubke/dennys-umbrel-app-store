"""Join through Umbrel HTTPS with simulated cameras and measure WebRTC reception."""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

domain, stage = sys.argv[1:]
origin = f"https://{domain}:18945"
fixture = Path(os.environ["RUNNER_TEMP"]) / "jitsi-meet"
screens = fixture / "screens"
screens.mkdir(exist_ok=True)
credentials = json.loads((fixture / "credentials.json").read_text())
room = "NorthSeaDesignReview" if stage == "initial" else "MondayCoffeeClub"

# Observe the peer connections without changing ICE, media or signalling.
observe = """
window.testPeers = [];
window.RTCPeerConnection = new Proxy(window.RTCPeerConnection, {
  construct(target, args) {
    const peer = Reflect.construct(target, args);
    window.testPeers.push(peer);
    return peer;
  }
});
"""
received = """async () => {
  for (const peer of window.testPeers) {
    if (peer.connectionState !== 'connected') continue;
    const stats = [...(await peer.getStats()).values()].filter(s => s.type === 'inbound-rtp');
    if (stats.some(s => s.kind === 'audio' && s.packetsReceived > 0) &&
        stats.some(s => s.kind === 'video' && s.framesDecoded > 0)) return true;
  }
  return false;
}"""


def enter(browser, name):
    ctx = browser.new_context(locale="en-US", viewport={"width": 1280, "height": 608},
                              device_scale_factor=1.5, permissions=["camera", "microphone"])
    ctx.add_init_script(observe)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.goto(f"{origin}/{room}", wait_until="domcontentloaded")
    page.locator("#premeeting-name-input").fill(name)
    assert page.evaluate("window.isSecureContext && !config.p2p.enabled")
    assert page.evaluate("config.websocket") == f"wss://{domain}:18945/xmpp-websocket"
    page.get_by_test_id("prejoin.joinMeeting").click()
    return page


def joined(page):
    page.wait_for_function("() => window.APP?.conference?.isJoined?.() === true")


def send(page, message):
    page.bring_to_front()
    field = page.locator("#chat-input-messagebox")
    if not field.is_visible():
        page.keyboard.press("c")
    field.fill(message)
    field.press("Enter")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--use-fake-device-for-media-stream", "--no-proxy-server",
                                      "--disable-backgrounding-occluded-windows"])
    print("Checking moderator prompt and account", stage)
    host = enter(browser, "Nora Hansen")
    try:
        host.get_by_text("Log-in", exact=True).first.click()
        host.locator("#login-dialog-username").fill(credentials["defaultUsername"])
        host.locator("#login-dialog-password").fill(credentials["defaultPassword"])
        host.get_by_role("button", name="Login", exact=True).click()
        joined(host)
        print("Authenticated host joined")
        if stage == "initial":
            guest = enter(browser, "Leo Jensen")
            joined(guest)
            print("Guest joined without credentials")
            for page in [host, guest]:
                page.wait_for_function(received, timeout=90000)
            print("Both browsers received audio packets and decoded video through JVB")
            host.evaluate("APP.conference.muteVideo(true)")
            guest.evaluate("APP.conference.muteVideo(true)")
            send(host, "Which cover should we use for the field guide?")
            send(guest, "The lighthouse. It stands out at a small size.")
            host.get_by_text("The lighthouse. It stands out at a small size.", exact=False).first.wait_for()
            send(host, "Good call. I'll send the new cover this afternoon.")
            host.wait_for_timeout(6000)
            host.mouse.move(635, 540)
            host.wait_for_timeout(500)
            host.screenshot(path=screens / "chat.png")
            host.goto(origin, wait_until="domcontentloaded")
            host.get_by_text("Start meeting", exact=True).first.wait_for()
            host.screenshot(path=screens / "home.png")
    except Exception:
        for ctx in browser.contexts:
            for page in ctx.pages:
                if not page.is_closed():
                    print("Meeting view", page.locator("body").inner_text()[:350])
                    print("WebRTC", page.evaluate("window.testPeers?.map(p => p.connectionState)"))
        raise
    finally:
        browser.close()
