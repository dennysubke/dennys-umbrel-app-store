"""Real, independent guest browsers on a temporary Umbrel HTTPS origin."""
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

origin, phase, folder = sys.argv[1:]
base = Path(folder)
shots = base / "screens"
shots.mkdir(exist_ok=True)
expect.set_options(timeout=35000)
message = "I can see the room. Ready when you are!"


def capture(page, name):
    page.mouse.move(1, 1)
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(650)
    page.screenshot(path=shots / f"{name}.png", animations="disabled")


def visit(url, name):
    ctx = browser.new_context(locale="en-US", color_scheme="light",
                              viewport={"width": 1368, "height": 648}, device_scale_factor=2)
    ctx.set_default_timeout(35000)
    ctx.grant_permissions(["microphone", "camera"], origin=origin)
    # Observe the real WebRTC counters without changing streams or signaling.
    ctx.add_init_script("""{
      const peers = [];
      window.RTCPeerConnection = class extends RTCPeerConnection {
        constructor(...args) { super(...args); peers.push(this); }
      };
      window.receives = async kind => {
        for (const pc of peers) {
          if (pc.connectionState !== 'connected') continue;
          for (const row of (await pc.getStats()).values()) {
            if (row.type === 'inbound-rtp' && row.kind === kind &&
                (kind === 'video' ? row.framesDecoded > 0 : row.packetsReceived > 0)) return true;
          }
        }
        return false;
      };
    }""")
    page = ctx.new_page()
    pages.append(page)
    assert page.goto(url, wait_until="domcontentloaded").ok
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    edit = page.locator(".c3-profile-editor button:visible").first
    edit.wait_for()
    nickname = page.locator('input[name="nickname"]')
    if not nickname.is_visible():
        edit.click()
    nickname.fill(name)
    nickname.press("Enter")
    nickname.wait_for(state="hidden")
    return page


def send(author, other, text):
    field = author.locator(".c3-compose-input textarea:visible")
    field.fill(text)
    field.press("Enter")
    other.get_by_text(text, exact=True).first.wait_for()


def check():
    if phase == "restart":
        guest = visit((base / "invite").read_text(), "Theo")
        guest.get_by_text(message, exact=True).first.wait_for()
        print("A fresh guest received the saved history after restart")
        return
    host = visit(origin, "Maya")
    capture(host, "home")
    host.locator('.c3-room-list-actions button[aria-haspopup="dialog"]').click()
    host.locator(".c3-identity-name input").fill("Movie night")
    host.locator(".c3-settings-footer button[type=submit]").click()
    panel = host.locator(".c3-room-invitation:visible")
    panel.wait_for()
    generate = panel.get_by_text("Create invitation", exact=True)
    link = panel.locator(".c3-invitation-link input")
    generate.or_(link).first.wait_for()
    if generate.is_visible():
        generate.click()
    expect(link).to_have_value(re.compile(r"https://.+/#.+"))
    invite = link.input_value()
    assert invite.startswith(origin + "/#") and "launch=" not in invite
    (base / "invite").write_text(invite)
    expect(panel.locator(".c3-room-code input")).to_have_value(re.compile(r"\d{3} \d{3}"))
    capture(host, "invite")
    host.keyboard.press("Escape")
    guest = visit(invite, "Leo")
    send(host, guest, "Film starts in five. Who has the popcorn?")
    send(guest, host, message)
    friend = visit(invite, "Zoe")
    send(friend, host, "Popcorn is here! Let's start with the short film.")
    print("Room created, six-digit code issued and three-way guest chat verified")
    capture(host, "chat")
    host.bring_to_front()
    host.get_by_role("button", name="Invite to Movie night", exact=True).first.click()
    panel.locator(".c3-room-code input").wait_for()
    capture(host, "invitation")
    host.keyboard.press("Escape")
    host.get_by_role("button", name="Start sharing", exact=True).first.click()
    host.locator(".c3-share-picker:visible").first.wait_for()
    capture(host, "sharing")
    host.keyboard.press("Escape")
    print("Share picker opened")
    for page in [host, guest]:
        page.bring_to_front()
        assert page.evaluate("""async () => {
          const s = await navigator.mediaDevices.getUserMedia({audio:true});
          const state = s.getAudioTracks()[0].readyState;
          s.getTracks().forEach(track=>track.stop());
          return state;
        }""") == "live"
        join = page.get_by_role("button", name="Join voice", exact=True).first
        join.click()
        page.locator(".c3-voice-room-row:visible").first.wait_for()
    host.bring_to_front()
    for page in [host, guest]:
        page.wait_for_function("() => window.receives('audio')", timeout=60000)
    print("WebRTC audio packets received in both directions")
    capture(host, "voice")
    host.get_by_role("button", name="Start sharing", exact=True).first.click()
    host.get_by_role("button", name="Share a screen", exact=True).first.click()
    guest.get_by_role("button", name="Watch", exact=True).first.click()
    guest.wait_for_function("() => window.receives('video')", timeout=60000)
    print("Guest decoded video frames from the shared screen")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=[
        "--no-proxy-server", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
        "--allow-loopback-in-peer-connection", "--autoplay-policy=no-user-gesture-required",
    ])
    pages = []
    try:
        check()
    except Exception:
        for index, page in enumerate(pages):
            print("Visible controls", page.locator("button:visible").evaluate_all(
                "els => els.map(el => el.ariaLabel || el.innerText).slice(0,40)"))
            capture(page, f"diagnostic-{phase}-{index}")
        raise
    finally:
        browser.close()
