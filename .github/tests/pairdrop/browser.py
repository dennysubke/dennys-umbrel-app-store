"""Verify direct browser transfers and browser-side pairing through Umbrel HTTPS."""
import hashlib
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


domain, phase, fixture = sys.argv[1:]
password = sys.stdin.readline().strip()
dashboard = f"https://{domain}"
origin = f"{dashboard}:3230"
expect.set_options(timeout=30000)


def client(browser, name):
    state = Path(fixture) / f"{name}.json"
    context = browser.new_context(
        base_url=origin, locale="en-US", accept_downloads=True,
        storage_state=state if phase == "restart" else None,
    )
    api = context.request
    for route in ["/", "/config"]:
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": password},
                    headers={"Origin": dashboard}).ok
    assert api.get("/config").json()["signalingServer"] is False
    page = context.new_page()
    settings = []

    def frame(raw):
        if isinstance(raw, str) and raw.startswith('{"type":"ws-config"'):
            settings.append(json.loads(raw)["wsConfig"])

    page.on("websocket", lambda socket: socket.on("framereceived", frame))
    page.goto("/")
    assert page.evaluate("window.isSecureContext")
    page.wait_for_function("() => !!sessionStorage.getItem('peer_id')")
    assert settings and settings[0]["rtcConfig"]["iceServers"] == []
    assert settings[0]["wsFallback"] is False
    display = page.locator("#display-name")
    if phase == "install":
        display.fill(name)
        display.press("Enter")
    expect(display).to_have_text(name)
    return page, state


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=[
        "--no-proxy-server", "--allow-loopback-in-peer-connection",
        "--disable-features=WebRtcHideLocalIpsWithMdns",
    ])
    left, left_state = client(browser, "Desk")
    right, right_state = client(browser, "Pocket")
    for page, peer in [(left, "Pocket"), (right, "Desk")]:
        expect(page.locator("x-peer.type-ip:not(.ws-peer) .name")).to_have_text(peer)
    print("Two authenticated clients discovered one another over WebRTC after", phase)

    # Exercise multiple chunks, explicit approval and an actual browser download.
    data = bytes(range(256)) * 5000 + phase.encode()
    left.locator('x-peer input[type="file"]').set_input_files({
        "name": "sample.bin", "mimeType": "application/octet-stream", "buffer": data,
    })
    expect(right.locator("#receive-request-dialog[show] .file-name")).to_contain_text("sample")
    with right.expect_download(timeout=60000) as event:
        right.locator("#accept-request").click()
    received = event.value
    assert received.suggested_filename == "sample.bin"
    assert hashlib.sha256(received.path().read_bytes()).digest() == hashlib.sha256(data).digest()
    right.locator("#receive-file-dialog button[close]").click()
    print("Verified a 1.28 MB file by SHA-256")

    message = "Back to the desk ✓ " + phase
    right.locator("x-peer label").click(button="right")
    right.locator("#send-text-dialog [role=textbox]").fill(message)
    right.locator("#send-text-dialog button[type=submit]").click()
    expect(left.locator("#receive-text-dialog[show] #text")).to_have_text(message)
    left.locator("#receive-text-dialog #close").click()
    print("Verified a Unicode message in the reverse direction")

    if phase == "install":
        left.locator("#pair-device").click()
        key = left.locator("#pair-device-dialog[show] .key").inner_text().replace(" ", "")
        assert re.fullmatch(r"[0-9]{6}", key)
        right.locator("#pair-device").click()
        for index, digit in enumerate(key):
            right.locator("#pair-device-dialog[show] input").nth(index).fill(digit)
    for page, state in [(left, left_state), (right, right_state)]:
        expect(page.locator("x-peer.type-secret")).to_have_count(1)
        expect(page.locator("#edit-paired-devices")).to_be_visible()
        if phase == "install":
            # Keep PairDrop's local data only. Log in afresh after the restart.
            origins = page.context.storage_state(indexed_db=True)["origins"]
            state.write_text(json.dumps({"cookies": [], "origins": [
                item for item in origins if item["origin"] == origin
            ]}))
    browser.close()
    print("Confirmed browser-side pairing after", phase)
