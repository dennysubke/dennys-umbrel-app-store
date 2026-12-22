"""Use independent owner and member browser sessions on a disposable Umbrel."""
import secrets
import sys
from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
origin = f"https://{domain}:4991"
password = sys.stdin.readline().strip()
member_password = sys.stdin.readline().strip()
first = phase == "install"
message = "The next rehearsal starts at seven."


def sign_in(identity, secret, link="/"):
    page = browser.new_page(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 900})
    page.set_default_timeout(20000)
    page.add_init_script("""
        window.peers = [];
        window.RTCPeerConnection = class extends RTCPeerConnection {
            constructor(...args) { super(...args); window.peers.push(this); }
        }
    """)
    page.goto(link, wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext")
    page.get_by_test_id("connect-identity-input").fill(identity)
    page.get_by_test_id("connect-password-input").fill(secret)
    page.get_by_test_id("connect-button").click()
    if link != "/":
        page.get_by_text("I've saved it", exact=True).click()
    page.get_by_test_id("server-view").wait_for()
    # Both new and returning members should land directly in the server.
    page.get_by_test_id("server-menu-trigger").click(trial=True)
    return page


def channel(page, title):
    # The sortable control sets aria-disabled on non-moderators. They can still enter the channel.
    label = page.get_by_test_id("channel-item").get_by_text(title, exact=True)
    label.wait_for()
    label.click(force=True)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=[
        "--no-proxy-server", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"
    ])
    api = pw.request.new_context(base_url=origin)
    health = api.get("/healthz")
    assert health.ok and health.json()["status"] == "ok"
    assert health.headers["x-sharkord-version"] == "0.0.35"
    unknown = {"identity": "uninvited", "password": secrets.token_hex(18)}
    unknown_status = api.post("/login", data=unknown).status
    assert unknown_status == 400, unknown_status
    owner = sign_in("admin", password)
    owner.get_by_test_id("server-menu-trigger").click()
    owner.get_by_test_id("server-menu-server-settings").wait_for()
    link = "/"
    if first:
        owner.get_by_test_id("server-menu-server-settings").click()
        owner.get_by_text("Invites", exact=True).click()
        owner.get_by_role("button", name="Create Invite").click()
        dialog = owner.get_by_role("dialog").last
        code = secrets.token_hex(12)
        dialog.locator("input").first.fill(code)
        dialog.get_by_placeholder("Max uses").fill("1")
        dialog.get_by_role("button", name="Create Invite").click()
        owner.get_by_text("Invite created", exact=True).wait_for()
        owner.context.close()
        owner = sign_in("admin", password)
        link = "/?invite=" + code
    else:
        owner.keyboard.press("Escape")
    member = sign_in("member", member_password, link)
    if first:
        assert api.post("/login", data={**unknown, "invite": code}).status == 400
    print("Owner, private registration and member login verified on", phase)
    for page in [owner, member]:
        channel(page, "General Text")
        page.get_by_test_id("message-compose-editor").first.wait_for()
    if first:
        editor = member.get_by_test_id("message-compose-editor").first
        editor.press_sequentially(message, delay=20)
        expect(editor).to_contain_text(message)
        editor.press("Enter")
    for page in [owner, member]:
        expect(page.get_by_test_id("message-item").filter(has_text=message)).to_have_count(1, timeout=15000)
    print("Verified message delivery on", phase)
    if first:
        for page in [owner, member]:
            channel(page, "General Voice")
            page.get_by_text("Voice connected", exact=True).first.wait_for()
        owner.get_by_role("button", name="Turn on camera", exact=True).first.click()
        member.wait_for_function("""async () => {
            const received = new Set();
            for (const pc of window.peers) {
                if (pc.connectionState !== 'connected') continue;
                for (const s of (await pc.getStats()).values())
                    if (s.type === 'inbound-rtp' && s.bytesReceived > 0) received.add(s.kind);
            }
            return received.has('audio') && received.has('video');
        }""", timeout=35000)
        print("Second browser received both audio and video from the owner")
    browser.close()
