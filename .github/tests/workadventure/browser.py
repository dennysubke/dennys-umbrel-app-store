"""Join a locally hosted office from the dashboard, then share it with a second guest."""
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


ORIGIN = (Path(os.environ["RUNNER_TEMP"]) / "workadventure-test" / "origin").read_text().strip()
ROOM = ORIGIN + "/~/office/office.wam"


def start_context(browser):
    context = browser.new_context(ignore_https_errors=True, locale="en-US", viewport={"width": 1280, "height": 800})
    context.set_default_timeout(90000)
    context.grant_permissions(["camera", "microphone"], origin=ORIGIN)
    return context


def enter_office(page, nickname):
    sockets = []
    frames = []
    page.on("pageerror", lambda error: print("Browser:", str(error).splitlines()[0][:200], flush=True))

    def observe(socket):
        url = urlsplit(socket.url)
        if url.path == "/ws/room":
            assert url.scheme == "wss" and url.netloc == urlsplit(ORIGIN).netloc
            sockets.append(socket)
            socket.on("framereceived", lambda frame: frames.append(frame) if isinstance(frame, bytes) else None)

    page.on("websocket", observe)
    page.wait_for_url(ROOM + "*")
    player = page.get_by_test_id("loginSceneNameInput")
    player.fill(nickname)
    player.press("Enter")
    page.locator("button.selectCharacterSceneFormSubmit").click()
    page.get_by_role("button", name="Save", exact=True).click()
    microphone = page.get_by_test_id("microphone-button")
    install_prompt = page.get_by_test_id("pwa-install-skip")
    install_prompt.or_(microphone).first.wait_for()
    if install_prompt.is_visible():
        install_prompt.click()
    microphone.wait_for()
    assert page.evaluate("window.isSecureContext && Boolean(navigator.mediaDevices)")
    assert page.evaluate("new URL(window.env.ICON_URL, location.href).origin") == ORIGIN
    assert page.evaluate("window.env.PUBLIC_MAP_STORAGE_PREFIX") == "/map-storage"
    assert sockets and any(not socket.is_closed() for socket in sockets)
    return frames


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=[
        "--ignore-certificate-errors", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
        "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
    ])
    owner = start_context(browser)
    dashboard = owner.new_page()
    dashboard.goto("https://umbrel.local/", wait_until="domcontentloaded")
    password = dashboard.locator('input[type="password"]')
    password.fill("disposable-wa-host")
    password.press("Enter")
    icon = dashboard.get_by_role("button").filter(has=dashboard.get_by_text("WorkAdventure", exact=True))
    icon.click()
    # umbrelOS shows the map uploader credentials before opening a fresh installation.
    credentials = dashboard.get_by_role("dialog", name="Open WorkAdventure")
    with dashboard.expect_popup() as opened:
        credentials.get_by_role("button", name="Open WorkAdventure", exact=True).click()
    alice = opened.value
    alice_frames = enter_office(alice, "OrbitAlice")

    guest = start_context(browser)
    bob = guest.new_page()
    bob.goto(alice.url, wait_until="commit")
    bob_frames = enter_office(bob, "OrbitBob")

    # The backend sends the nearby participant's public name in room events.
    for _ in range(60):
        if any(b"OrbitBob" in frame for frame in alice_frames) and any(b"OrbitAlice" in frame for frame in bob_frames):
            break
        bob.wait_for_timeout(500)
    else:
        raise AssertionError("The two clients did not receive each other's presence over the room WebSocket.")
    print("Both guests joined the same office and saw each other's presence over WSS.")
    browser.close()
