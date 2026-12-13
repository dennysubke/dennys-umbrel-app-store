"""Open the actual Selkies client with an Umbrel session in a clean browser."""

import io
import sys
import time

from PIL import Image
from playwright.sync_api import sync_playwright



def blue_buttons(page):
    """Locate the blue actions in the bottom half of the streamed SimpleX window."""
    screen = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
    width, height = screen.size
    # Ignore artwork on the left. Sample across the buttons, including gaps in lettering.
    xs = range(width * 2 // 5, width - 15, 5)
    ys = range(height // 2, height - 10, 5)
    pixels = screen.load()
    buttons = []
    for x in xs:
        blue = [y for y in ys if pixels[x, y][0] < 80 and pixels[x, y][1] > 80 and pixels[x, y][2] > 185]
        if len(blue) < 4:
            continue
        if not buttons or x - buttons[-1][-1][0] > 20:
            buttons.append([])
        buttons[-1].append((x, blue[len(blue) // 2]))
    return [b[len(b) // 2] for b in buttons if len(b) > 18]


def wait_for_buttons(page, count):
    for _ in range(45):
        positions = blue_buttons(page)
        if len(positions) == count:
            return positions
        page.wait_for_timeout(500)
    raise AssertionError(f"Expected {count} SimpleX actions, saw {positions}")


domain, stage = sys.argv[1:]
origin = f"https://{domain}:8964"
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    login = context.request.post(
        f"https://{domain}/trpc/user.login",
        data={"password": "disposable-simplex-chat-host"},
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
    # Streaming packets alone do not rule out a blank desktop. Check SimpleX itself.
    _, create = wait_for_buttons(page, 2)
    if stage == "install":
        page.mouse.click(*create)
        wait_for_buttons(page, 0)
        page.keyboard.type("Harbor", delay=100)
        wait_for_buttons(page, 1)
        print("Browser input enabled the Create profile button")
        # No profile is submitted and no network conditions are accepted.
    browser.close()
