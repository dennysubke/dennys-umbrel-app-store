"""Check the real Umbrel login and streamed window without interacting with Sparrow Wallet."""
import sys
import time
from playwright.sync_api import sync_playwright

origin = f"https://{sys.argv[1]}"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(viewport={"width": 1360, "height": 880})
    session = context.request.post(
        f"{origin}/trpc/user.login",
        data={"password": sys.stdin.read()},
        headers={"Origin": origin},
    )
    assert session.ok, session.status
    app = f"{origin}:18288/"
    for _ in range(45):
        response = context.request.get(app, max_redirects=0)
        if response.status == 200 and "noVNC" in response.text():
            break
        time.sleep(2)
    else:
        raise AssertionError(f"Desktop not available, HTTP {response.status}")

    for origin_header in ("https://unrelated.invalid", app.rstrip("/").replace("https:", "http:")):
        blocked = context.request.get(app + "websockify", headers={"Origin": origin_header}, max_redirects=0)
        assert blocked.status == 403, blocked.status
    page = context.new_page()
    page.on("pageerror", lambda error: print("Browser error", str(error)[:160]))
    frames = []
    page.on("websocket", lambda socket: socket.on(
        "framereceived", lambda packet: frames.append(len(packet))
    ))
    start = time.monotonic()
    page.goto(app, wait_until="domcontentloaded")
    assert "Sparrow Wallet" in page.title(), page.title()
    # Ignore the background and blank canvas until there is actual UI content.
    page.wait_for_function("""() => [...document.querySelectorAll('canvas')].some(c => {
        if (c.width < 1020 || c.height < 620 || !c.getBoundingClientRect().width) return false;
        const copy = document.createElement('canvas');
        copy.width = 128;
        copy.height = 80;
        const ctx = copy.getContext('2d');
        ctx.drawImage(c, 0, 0, 128, 80);
        const pixels = ctx.getImageData(0, 0, 128, 80).data;
        const shades = new Set();
        for (let i=0; i<pixels.length; i+=4) shades.add(pixels[i+1]);
        return shades.size > 28;
    })""", timeout=90000)
    assert "SAMEORIGIN" in response.headers.get("x-frame-options", "").upper()
    assert sum(frames) > 4000, "Missing desktop stream"
    print(f"Authenticated desktop rendered in {time.monotonic() - start:.2f} s")
    browser.close()
