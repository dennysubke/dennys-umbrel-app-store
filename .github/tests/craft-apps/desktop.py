"""Authenticate on a disposable Umbrel and observe the Selkies desktop stream."""

import time
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(ignore_https_errors=True)
    frames = []

    def record_frame(frame):
        if isinstance(frame, bytes) and len(frame) > 1024:
            frames.append(len(frame))

    page.on("websocket", lambda socket: socket.on("framereceived", record_frame))
    page.goto("https://localhost:8946/", wait_until="domcontentloaded")
    password = page.locator('input[type="password"]')
    password.wait_for(timeout=60000)
    assert urlparse(page.url).port == 2000, "Expected the Umbrel login screen"
    password.fill("local-craft-test-password")
    password.press("Enter")
    page.wait_for_url("https://localhost:8946/**", timeout=60000)
    assert page.evaluate("window.isSecureContext"), "Desktop requires a secure context"

    deadline = time.monotonic() + 90
    while not frames and time.monotonic() < deadline:
        page.wait_for_timeout(500)
    assert frames, "No binary desktop frames reached the authenticated browser"
    print(f"Authenticated desktop stream received a {max(frames)}-byte frame")
    browser.close()
