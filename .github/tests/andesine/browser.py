"""Use a fresh browser for each phase on a disposable umbrelOS installation."""
import sys
import time
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

domain, phase = sys.argv[1:]
password, owner = sys.stdin.read().splitlines()
origin = f"https://{domain}:18897"
dashboard = f"https://{domain}"
sentence = "The Larkspur notebook records every coastal survey."

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, viewport={"width": 1376, "height": 816})
    api = context.request
    for route in ["/", "/auth/sign-in", "/health", "/andesine-files/example"]:
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": password},
                    headers={"Origin": dashboard}).ok
    assert api.get("/health").ok
    assert api.get("/andesine-files/example").status == 403
    source = api.get("/andesine-source.tar.gz")
    assert source.ok and source.body()[:2] == bytes([31, 139])
    if phase == "install":
        assert api.post("/umbrel/owner", data={"password": "invalid"},
                        headers={"Origin": origin}).status == 401
    page = context.new_page()
    page.set_default_timeout(50000)
    sockets, images = [], []
    page.on("websocket", lambda socket: sockets.append(urlsplit(socket.url).path))
    page.on("response", lambda r: images.append(r.status)
            if urlsplit(r.url).path.startswith("/andesine-files/") else None)
    def report(response):
        route = urlsplit(response.url).path
        if route.startswith("/rpc/assets/"):
            print("Asset operation", route.split("/")[3][:18], response.status)
        if route.startswith("/andesine-files/"):
            print("Image download status", response.status)
        if response.status >= 400:
            print("HTTP error", response.status, route.split("/")[1][:20])

    page.on("response", report)
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator('input[type=password]').fill(owner)
    page.get_by_text("Open local workspace", exact=True).click()
    print("Signed in through the app password")
    if phase == "install":
        page.wait_for_url("**/auth/welcome*")
        template = page.get_by_role("button", name="Knowledge base", exact=False).first
        template.wait_for()
        # The server sends markup first. Solid attaches the delegated click handler
        # while hydrating the page. A click on static markup cannot create a workspace.
        page.wait_for_function("el => Boolean(el.$$click)", arg=template.element_handle())
        with page.expect_response(lambda r: urlsplit(r.url).path == "/rpc/workspaces/applyTemplate") as setup:
            template.click()
        print("Knowledge base template response", setup.value.status)
        assert setup.value.ok
        page.get_by_text("Your workspace is ready", exact=True).wait_for()
        page.get_by_text("Skip the tour", exact=True).click()
    editor = page.locator(".ProseMirror").first
    editor.wait_for()
    page.locator(".ProseMirror").get_by_text("Try it", exact=True).first.wait_for(state="attached")
    if phase == "install":
        print("Creating an entry with a real image through the editor")
        editor.click()
        page.keyboard.press("Control+End")
        page.keyboard.press("Enter")
        page.keyboard.insert_text(sentence)
        page.keyboard.press("Enter")
        page.evaluate("""async () => {
          const canvas = document.createElement('canvas');
          canvas.width = 180;
          canvas.height = 120;
          const ctx = canvas.getContext('2d');
          ctx.fillStyle = '#ff4b1f';
          ctx.fillRect(0,0,180,120);
          const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
          const transfer = new DataTransfer();
          transfer.items.add(new File([blob], 'field-notes.png', {type: 'image/png'}));
          document.activeElement.dispatchEvent(new ClipboardEvent('paste',
            {clipboardData: transfer, bubbles: true, cancelable: true}));
        }""")
    page.locator(".ProseMirror").get_by_text(sentence, exact=False).first.wait_for(state="attached")
    page.wait_for_function("""() => [...document.querySelectorAll('.ProseMirror img')]
      .some(im => im.naturalWidth === 180 && im.naturalHeight === 120)""")
    assert "/collab" in sockets
    for _ in range(80):
        if 200 in images:
            break
        page.wait_for_timeout(500)
    assert 200 in images, "Stored image must load from a signed URL"
    print("Verified the document, image and live editing connection")
    deadline = time.monotonic() + 70
    while True:
        page.keyboard.press("Control+k")
        page.wait_for_timeout(600)
        page.keyboard.type("Larkspur")
        page.wait_for_timeout(1500)
        if time.monotonic() > deadline:
            print("Search results panel visible", page.get_by_text("Entries", exact=True).first.is_visible())
        results = page.locator("body").inner_text().rsplit("Entries", 1)
        if len(results) == 2 and "Larkspur" in results[-1]:
            break
        if time.monotonic() > deadline:
            raise RuntimeError("Could not find the new text in the search index")
        page.keyboard.press("Escape")
        page.wait_for_timeout(1200)
    print("Verified full-text search after", phase)
    browser.close()
