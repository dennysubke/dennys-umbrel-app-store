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
    video_bytes = []

    def record_socket(socket):
        if "/api/websockets" in socket.url:
            socket.on("framereceived", lambda frame: video_bytes.append(len(frame)) if isinstance(frame, bytes) else None)

    page.on("websocket", record_socket)
    page.goto(f"{origin}/?socket_worker=false", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && typeof VideoDecoder === 'function'")
    deadline = time.monotonic() + 90
    while sum(video_bytes) < 32768 and time.monotonic() < deadline:
        page.wait_for_timeout(500)
    assert sum(video_bytes) >= 32768, f"Received {sum(video_bytes)} stream bytes"
    print(f"Authenticated desktop stream delivered {sum(video_bytes)} bytes over WSS")
    browser.close()
