"""Check access control and the authenticated desktop stream through umbrelOS."""
import sys
import time

from playwright.sync_api import sync_playwright

domain, architecture = sys.argv[1:]
dashboard = "https://" + domain
url = dashboard + ":18491/"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(viewport={"width": 1380, "height": 810})
    api = context.request
    assert api.get(url, max_redirects=0).status in {301, 302, 303, 307, 308, 401, 403}
    login = api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read()},
                     headers={"Origin": dashboard})
    assert login.ok, login.status
    page = context.new_page()
    sizes = []

    def frame(data):
        if isinstance(data, bytes) and len(data) > 1000:
            sizes.append(len(data))

    page.on("websocket", lambda socket: socket.on("framereceived", frame))
    page.on("pageerror", lambda error: print("Desktop client error", str(error)[:150]))
    response = page.goto(url + ("?socket_worker=false" if architecture == "arm64" else ""),
                         wait_until="domcontentloaded")
    assert response.ok and page.evaluate("window.isSecureContext")
    deadline = time.monotonic() + 85
    while sum(sizes) < 15000 and time.monotonic() < deadline:
        page.wait_for_timeout(500)
    print("Authenticated desktop", page.title(), "binary data received", sum(sizes))
    assert sum(sizes) >= 15000, "Desktop frames missing from authenticated WebSocket"
    browser.close()
