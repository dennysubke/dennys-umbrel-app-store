"""Exercise the normal host and guest flow through Umbrel's HTTPS gateway."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def meeting_context(browser, origin):
    context = browser.new_context(locale="en-US", viewport={"width": 1360, "height": 770})
    context.set_default_timeout(90000)
    context.grant_permissions(["camera", "microphone"], origin=origin)
    return context


def open_room(page, origin, credentials, room):
    page.goto(origin, wait_until="domcontentloaded")
    page.locator("#username").fill(credentials["defaultUsername"])
    page.locator("#password").fill(credentials["defaultPassword"])
    page.locator("#loginButton").click()
    page.locator("#roomName").fill(room)
    page.locator("#joinSelectRoomButton").click()
    link = page.locator('.swal2-popup [data-template-text="roomURL"]')
    try:
        link.wait_for()
    except Exception:
        print("Meeting page", urlsplit(page.url).path, page.title(), flush=True)
        print("Browser state", page.evaluate("""() => ({
          ready: document.readyState, secure: isSecureContext,
          socket: typeof signalingSocket !== 'undefined' && signalingSocket?.connected,
          scripts: [typeof io, typeof Swal, typeof filterXSS, typeof fabric, typeof UAParser],
          title: document.querySelector('.swal2-title')?.textContent,
          waiting: document.querySelector('#waitingRoomHeading')?.textContent,
          video: document.querySelector('#myVideo')?.readyState
        })"""), flush=True)
        raise
    invite = link.inner_text()
    assert invite == f"{origin}/join/{room}"
    page.get_by_role("button", name="Close", exact=True).click()
    return invite


def join_room(page, invite, name):
    page.goto(invite, wait_until="domcontentloaded")
    page.locator('input#usernameInput[type="text"]:visible').fill(name)
    page.get_by_role("button", name="Join meeting", exact=True).click()


def check_media(page):
    page.wait_for_function("""() => {
      const video = document.querySelector('video[id$="___video"]');
      return video?.videoWidth > 0 && video.readyState >= 2 &&
             Object.values(chatDataChannels).some(channel => channel.readyState === 'open');
    }""", timeout=90000)
    media = page.evaluate("""async () => {
      const peer = Object.values(peerConnections)[0];
      const stats = [...(await peer.getStats()).values()].filter(s => s.type === 'inbound-rtp');
      return {video: stats.some(s => s.kind === 'video' && s.framesDecoded > 0),
              audio: stats.some(s => s.kind === 'audio' && s.packetsReceived > 0)};
    }""")
    assert media == {"video": True, "audio": True}, media
    assert page.evaluate("isSecureContext && signalingSocket.connected && signalingSocket.io.engine.transport.name === 'websocket'")


def run(state):
    origin = (state / "origin").read_text().strip()
    creds = json.loads((state / "credentials.json").read_text())
    room = "Community-Meeting"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=[
            "--ignore-certificate-errors-spki-list=" + (state / "spki").read_text().strip(),
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
            "--autoplay-policy=no-user-gesture-required", "--allow-loopback-in-peer-connection",
        ])
        host = meeting_context(browser, origin).new_page()
        guest = meeting_context(browser, origin).new_page()
        host.on("pageerror", lambda error: print("Meeting script error", error.name, str(error).splitlines()[0][:180], flush=True))
        host.on("requestfailed", lambda request: print("Request failed", urlsplit(request.url).hostname, urlsplit(request.url).path, request.failure, flush=True))
        host.on("websocket", lambda socket: socket.on("socketerror", lambda _: print("Signaling socket error", flush=True)))
        guest.goto(f"{origin}/join/{room}", wait_until="domcontentloaded")
        guest.locator("#waitingRoomHeading").wait_for()
        invite = open_room(host, origin, creds, room)
        join_room(guest, invite, "Robin")
        for page in [host, guest]:
            check_media(page)
        host.locator("#chatRoomBtn").click()
        host.locator("#msgerInput").fill("The meeting link works.")
        host.locator("#msgerSendBtn").click()
        guest.get_by_text("The meeting link works.", exact=True).first.wait_for(state="attached")
        print("Host sign-in, guest invitation, two-way audio/video and peer chat passed.")
        browser.close()


if __name__ == "__main__":
    run(Path(os.environ["RUNNER_TEMP"]) / "mirotalk-p2p")
