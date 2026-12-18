"""Verify first-run setup, live drawing and a new login after restart."""
from pathlib import Path
import re
import secrets
import sys
from playwright.sync_api import expect, sync_playwright

host, phase, folder = sys.argv[1:]
base = "https://" + host
origin = base + ":13041"
fixture = Path(folder)
password = fixture / "excaliself-password"
title = "Trip board"
expect.set_options(timeout=45000)

# Count dark pixels in the scene only. Excalidraw paints the controls,
# selection and remote pointers on separate layers.
has_shape = """() => {
  const c = document.querySelector("canvas.excalidraw__canvas.static");
  if (!c || !c.width || !c.height) return false;
  const data = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
  let ink = 0;
  for (let i = 0; i < data.length; i += 4) {
    if (data[i+3] && data[i] < 150 && ++ink > 500) return true;
  }
  return false;
}"""


def verify(context):
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="networkidle")
    assert page.evaluate("window.isSecureContext")
    if phase == "install":
        expect(page).to_have_url(origin + "/setup")
        password.write_text(secrets.token_hex(18))
    else:
        expect(page).to_have_url(re.compile(re.escape(origin) + r"/login(?:\?.*)?$"))
    page.locator('input[type="email"]').fill("owner@example.com")
    page.locator('input[type="password"]').fill(password.read_text())
    page.locator('button[type="submit"]').click()
    skip = page.get_by_role("button", name="Skip tour")
    if phase == "install":
        skip.click()
    expect(page.get_by_role("heading", name="Recent")).to_be_visible()
    if skip.is_visible():
        skip.click()
    print("Signed in after", phase)
    if phase == "install":
        page.get_by_role("main").get_by_role("button", name="New drawing", exact=True).click()
        name = page.get_by_role("dialog").get_by_role("textbox")
        name.fill(title)
        name.press("Enter")
        page.get_by_role("button", name="Share", exact=True).click()
        page.get_by_role("button", name="Create share link").click()
        expect(page.get_by_role("button", name="Stop sharing")).to_be_visible()
        page.get_by_role("button", name="Close", exact=True).click()
        # A second tab joins the members-only room through Umbrel's gateway.
        peer = context.new_page()
        with peer.expect_websocket(predicate=lambda ws: ws.url.startswith(
                origin.replace("https:", "wss:") + "/ws/rooms/")) as connection:
            peer.goto(page.url, wait_until="networkidle")
        expect(peer.locator("canvas.interactive")).to_be_visible()
        assert not connection.value.is_closed() and not peer.evaluate(has_shape)
        page.bring_to_front()
        page.get_by_role("button", name="Rectangle", exact=True).click()
        page.mouse.move(455, 240)
        page.mouse.down()
        page.mouse.move(747, 380, steps=12)
        page.mouse.up()
        page.keyboard.press("Escape")
        page.wait_for_function(has_shape)
        peer.wait_for_function(has_shape)
        assert not connection.value.is_closed()
        print("A rectangle reached a second live canvas over WebSocket")
    else:
        page.get_by_role("link", name=title, exact=True).first.click()
        expect(page.locator("canvas.interactive")).to_be_visible()
        page.wait_for_function(has_shape)
        print("The saved rectangle is visible after restart")


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin, locale="en-US", color_scheme="light",
                              viewport={"width": 1360, "height": 760})
    client = ctx.request
    for path in ("/", "/setup", "/api/health"):
        assert client.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    assert client.post(base + "/trpc/user.login", data={"password": sys.stdin.read()},
                       headers={"Origin": base}).ok
    assert client.get("/api/health").json()["status"] == "ok"
    verify(ctx)
    browser.close()
