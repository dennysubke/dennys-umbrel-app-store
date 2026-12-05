import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

mode = sys.argv[1]
origin = os.environ.get("PUTER_TEST_ORIGIN", "https://umbrel.local:4100")
password = os.environ["PUTER_TEST_PASSWORD"]
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN"))
    page = browser.new_page(ignore_https_errors=True, locale="en-US")
    page.set_default_timeout(45000)
    uploads = []
    page.on("response", lambda r: uploads.append(r.status) if r.request.method == "PUT" and
            urlsplit(r.url).path.startswith("/puter-local/") else None)
    page.goto(origin + "/desktop", wait_until="domcontentloaded")
    page.locator("input.email_or_username").fill("admin")
    page.locator("input.password").fill(password)
    page.locator("input.password").press("Enter")
    page.wait_for_function("() => window.user?.username === 'admin' && window.socket?.connected")
    assert page.evaluate("async () => (await puter.auth.getUser()).username") == "admin"
    assert page.evaluate("() => window.api_origin === location.origin && window.gui_origin === location.origin")
    if mode == "write":
        page.evaluate("""async () => {
            await puter.fs.upload([new File(['Stored on Umbrel'], 'community-store.txt', {type: 'text/plain'})], '/admin/Documents');
            await puter.kv.set('umbrel-smoke', {saved: true});
        }""")
        assert uploads and all(200 <= status < 300 for status in uploads), uploads
    if mode == "legacy":
        assert page.evaluate("async () => (await puter.kv.get('previous-setting')).enabled") is True
        assert page.evaluate("async () => (await (await puter.fs.read('/admin/.policy/drivers.json')).text()).includes('rate-limit')")
    else:
        assert page.evaluate("async () => (await puter.fs.read('/admin/Documents/community-store.txt')).text()") == "Stored on Umbrel"
        assert page.evaluate("async () => (await puter.kv.get('umbrel-smoke')).saved") is True
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => window.user?.username === 'admin' && window.socket?.connected")
    assert page.request.get(origin + "/puter-local/unsigned").status == 403
    print(f"{mode}: desktop, login, WebSocket, files, key-value data and session reload passed")
    browser.close()
