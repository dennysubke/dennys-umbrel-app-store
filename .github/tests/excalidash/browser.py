"""Install a local account, draw through HTTPS, then reopen the saved canvas."""
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


domain, phase, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28407"
owner, admin = sys.stdin.read().split()
email = "alex@example.org"
record = Path(fixture) / "drawing.txt"
expect.set_options(timeout=30000)


def read_setup_code():
    # Use the same log view as the Umbrel owner. Never print its contents.
    for _ in range(10):
        logs = subprocess.check_output([
            "docker", "exec", "excalidash-host", "umbreld", "client",
            "apps.logs.query", "--appId", "denny-excalidash",
        ], text=True, timeout=15)
        codes = re.findall(r"One-time admin setup code [^:\n]+: ([A-Z2-9]{4}-[A-Z2-9]{4})", logs)
        if codes:
            return codes[-1]
        time.sleep(1)
    raise RuntimeError("The Umbrel logs did not contain the first-run code")


def open_app(browser):
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    for path in ("/", "/api/auth/status", "/api/drawings"):
        result = context.request.get(path, max_redirects=0)
        assert result.status in (301, 302, 303, 307, 308) and "/app-auth" in result.headers["location"], path
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open ExcaliDash").click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    return page


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    page = open_app(browser)
    api = page.context.request
    if phase == "install":
        page.get_by_role("button", name="Enable Authentication").click()
        expect(page.locator("#setupCode")).to_be_visible()
        page.locator("#name").fill("Alex Morgan")
        page.locator("#setupCode").fill(read_setup_code())
    else:
        expect(page.locator("#email")).to_be_visible()
        assert api.get("/api/auth/status").json()["bootstrapRequired"] is False
    page.locator("#email").fill(email)
    page.locator("#password").fill(admin)
    page.locator('form button[type="submit"]').click()
    new_drawing = page.get_by_role("button", name="New Drawing")
    expect(new_drawing.first).to_be_visible()
    assert api.get("/api/auth/me").json()["user"]["role"] == "ADMIN"
    tokens = [c for c in page.context.cookies() if c["name"] == "excalidash-access-token"]
    assert tokens and all(c["secure"] and c["httpOnly"] for c in tokens)
    if phase == "install":
        new_drawing.first.click()
        page.wait_for_url(origin + "/editor/*")
        drawing = page.url.rsplit("/", 1)[-1]
        assert re.fullmatch(r"[a-zA-Z0-9_-]+", drawing)
        record.write_text(drawing)
    else:
        drawing = record.read_text()
        expect(page.get_by_text("Untitled Drawing", exact=True).first).to_be_visible()
        page.goto("/editor/" + drawing)
    expect(page.locator("canvas.interactive").first).to_be_visible()
    expect(page.get_by_title("Version History")).to_be_visible()
    if phase == "install":
        page.locator('label[title^="Rectangle"]').first.click()
        expect(page.locator('input[aria-label="Rectangle"]').first).to_be_checked()
        page.mouse.move(450, 320)
        page.mouse.down()
        page.mouse.move(815, 530, steps=10)
        page.mouse.up()
    path = "/api/drawings/" + drawing
    for _ in range(40):
        result = api.get(path)
        assert result.ok, result.status
        if any(e["type"] == "rectangle" and not e.get("isDeleted") for e in result.json()["elements"]):
            break
        page.wait_for_timeout(500)
    else:
        raise AssertionError("The drawing did not retain the rectangle")
    assert api.get(path + "/history").json()["snapshots"]
    page.get_by_title("Version History").click()
    expect(page.get_by_text("Version history", exact=True).first).to_be_visible()
    assert api.get("/socket.io/?EIO=4&transport=polling").text().startswith('0{"sid":')
    print(f"{phase} passed for admin login, editor, saved rectangle, history and Socket.IO")
    browser.close()
