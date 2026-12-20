"""Join through Umbrel HTTPS with simulated cameras and measure WebRTC reception."""
import json
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

domain, stage = sys.argv[1:]
origin = f"https://{domain}:18945"
fixture = Path(os.environ["RUNNER_TEMP"]) / "jitsi-meet"
screens = fixture / "screens"
screens.mkdir(exist_ok=True)
credentials = json.loads((fixture / "credentials.json").read_text())
room = "WeekendTravelClub" if stage == "initial" else "MondayCoffeeClub"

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
    const report = await peer.getStats();
    const entries = [...report.values()];
    const stats = entries.filter(s => s.type === 'inbound-rtp');
    const transport = entries.find(s => s.type === 'transport' && s.selectedCandidatePairId);
    const pair = report.get(transport?.selectedCandidatePairId);
    const remote = report.get(pair?.remoteCandidateId);
    const audio = stats.filter(s => s.kind === 'audio').reduce((n, s) => n + s.packetsReceived, 0);
    const video = stats.filter(s => s.kind === 'video').reduce((n, s) => n + (s.framesDecoded || 0), 0);
    if (audio > 0 && video > 0 && remote) {
      return {audio, video, address: remote.address, port: remote.port, protocol: remote.protocol};
    }
  }
  return { audio: 0, video: 0 };
}"""


def wait_for_media(page, previous, timeout):
    # Evaluate and await getStats on each poll. A Promise by itself is truthy.
    deadline = time.monotonic() + timeout
    while True:
        counts = page.evaluate(received)
        if counts["audio"] > previous["audio"] and counts["video"] > previous["video"]:
            assert counts["protocol"] == "udp" and counts["port"] == 18946, counts
            assert counts["address"] == os.environ["MEET_LAN_IP"], counts
            return counts
        if time.monotonic() > deadline:
            raise AssertionError(f"Media stalled: {previous} -> {counts}")
        page.wait_for_timeout(400)


def enter(browser, name):
    ctx = browser.new_context(locale="en-US", viewport={"width": 1280, "height": 608},
                              device_scale_factor=1.5)
    ctx.add_init_script(observe)
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.goto(f"{origin}/{room}", wait_until="domcontentloaded")
    page.locator("#premeeting-name-input").fill(name)
    assert page.evaluate("window.isSecureContext && !config.p2p.enabled")
    assert page.evaluate("config.websocket") == f"wss://{domain}:18945/xmpp-websocket"
    # Let the device check finish before joining, as a user would.
    page.wait_for_function("""() => [...document.querySelectorAll('video')].some(
        v => v.readyState >= 2 && v.videoWidth > 0 && !v.paused)""")
    print("Camera preview active", name)
    page.get_by_test_id("prejoin.joinMeeting").click()
    return page


def joined(page):
    page.wait_for_function("() => window.APP?.conference?.isJoined?.() === true")


def enable_media(page):
    page.bring_to_front()
    # If Jitsi joined muted, turn on the microphone and camera via the UI.
    if page.evaluate("APP.conference.isLocalAudioMuted()"):
        page.keyboard.press("m")
    if page.evaluate("APP.conference.isLocalVideoMuted()"):
        page.keyboard.press("v")
    page.wait_for_function("""() => !APP.conference.isLocalAudioMuted() &&
        !APP.conference.isLocalVideoMuted()""", timeout=20000)


def send(page, message):
    page.bring_to_front()
    field = page.locator("#chat-input-messagebox")
    if not field.is_visible():
        page.keyboard.press("c")
    field.fill(message)
    field.press("Enter")


def launch(pw, role):
    args = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
            "--no-proxy-server",
            "--disable-backgrounding-occluded-windows"]
    feed = fixture / f"{role}.y4m"
    if feed.is_file():
        args.append(f"--use-file-for-fake-video-capture={feed}")
    return pw.chromium.launch(args=args)


with sync_playwright() as pw:
    browser = launch(pw, "host")
    visitor = None
    print("Checking moderator prompt and account", stage)
    host = enter(browser, "Nora")
    try:
        host.get_by_text("Log-in", exact=True).first.click()
        host.locator("#login-dialog-username").fill(credentials["defaultUsername"])
        host.locator("#login-dialog-password").fill(credentials["defaultPassword"])
        host.get_by_role("button", name="Login", exact=True).click()
        joined(host)
        print("Authenticated host joined")
        if stage == "initial":
            visitor = launch(pw, "guest")
            guest = enter(visitor, "Alex")
            joined(guest)
            print("Guest joined without credentials")
            enable_media(host)
            enable_media(guest)
            started = {}
            for page in (host, guest):
                started[page] = wait_for_media(page, {"audio": 0, "video": 0}, 90)
            print("Both browsers received audio packets and decoded video through JVB")
            host.bring_to_front()
            host.wait_for_timeout(6500)
            host.mouse.move(585, 410)
            host.wait_for_timeout(500)
            host.screenshot(path=screens / "speaker.png")
            host.keyboard.press("w")
            host.wait_for_timeout(1800)
            host.mouse.move(690, 440)
            host.wait_for_timeout(400)
            host.screenshot(path=screens / "tiles.png")
            for page in (host, guest):
                current = wait_for_media(page, started[page], 30)
                print("Incoming media counters after nine seconds", started[page], current)
                page.wait_for_function("""() => [...document.querySelectorAll('video')].some(
                    v => v.readyState >= 2 && v.videoWidth > 0 && !v.paused &&
                    v.srcObject?.getVideoTracks().some(t => t.readyState === 'live' && t.enabled))""",
                    timeout=15000)
            host.keyboard.press("w")
            host.evaluate("APP.conference.muteVideo(true)")
            guest.evaluate("APP.conference.muteVideo(true)")
            send(host, "Where should we meet on Sunday?")
            send(guest, "By the lighthouse, right next to the pier.")
            host.get_by_text("By the lighthouse, right next to the pier.", exact=False).first.wait_for()
            send(host, "Perfect. See you there at ten!")
            host.wait_for_timeout(6000)
            host.mouse.move(640, 408)
            host.wait_for_timeout(500)
            host.screenshot(path=screens / "chat.png")
            host.goto(origin, wait_until="domcontentloaded")
            host.get_by_text("Start meeting", exact=True).first.wait_for()
            host.locator("input:visible").first.fill("SundayCoffeeClub")
            host.locator("input:visible").first.blur()
            host.screenshot(path=screens / "home.png")
    except Exception:
        for ctx in browser.contexts + (visitor.contexts if visitor else []):
            for page in ctx.pages:
                if not page.is_closed():
                    print("Meeting view", page.locator("body").inner_text()[:350])
                    print("WebRTC", page.evaluate("""window.testPeers?.map(p => ({
                      state: p.connectionState, ice: p.iceConnectionState,
                      receivers: p.getReceivers().map(r => [r.track.kind, r.track.muted]),
                      senders: p.getSenders().map(s => [s.track?.kind, s.track?.enabled])
                    }))"""))
                    print("Media", page.evaluate(received))
        raise
    finally:
        if visitor:
            visitor.close()
        browser.close()
