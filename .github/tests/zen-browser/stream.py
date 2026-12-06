"""Open the actual Selkies client with an Umbrel session in a clean browser."""

import sys
import time

from playwright.sync_api import sync_playwright


domain, origin = sys.argv[1:]
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    # The caller already checks the device's CA with curl. Chromium uses its own trust store.
    context = browser.new_context(ignore_https_errors=True, viewport={"width": 1280, "height": 800})
    login = context.request.post(
        f"https://{domain}/trpc/user.login",
        data={"password": "disposable-zen-host"},
        headers={"Origin": f"https://{domain}"},
    )
    assert login.ok, login.status
    page = context.new_page()
    video_packets = []

    def record_frame(frame):
        if not isinstance(frame, bytes):
            return
        # Selkies 2.3 sends JPEG stripes (0x03) or encoded video frames (0x04).
        jpeg = frame[:1] == b"\x03" and frame[6:8] == b"\xff\xd8"
        video = frame[:1] == b"\x04" and len(frame) > 12 and any(frame[6:8]) and any(frame[8:10])
        if jpeg or video:
            video_packets.append(len(frame))

    def record_socket(socket):
        if "/api/websockets" in socket.url:
            socket.on("framereceived", record_frame)

    page.on("websocket", record_socket)
    page.goto(f"{origin}/?socket_worker=false", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && typeof VideoDecoder === 'function'")
    deadline = time.monotonic() + 90
    while not video_packets and time.monotonic() < deadline:
        page.wait_for_timeout(500)
    assert video_packets, "The authenticated WebSocket did not deliver desktop video"
    print(f"Authenticated desktop stream delivered {len(video_packets)} video packets over WSS")
    browser.close()
