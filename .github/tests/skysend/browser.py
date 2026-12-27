"""Two independent browsers on the disposable Umbrel host. All data is synthetic."""

import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

NAME = "Coastal trail.gpx"
TEXT = "Meet at the south pier at 9 am. Bring the printed trail map."
PAYLOAD = b"<gpx><metadata><name>South Pier</name></metadata></gpx>" + b" " * 262144
ATTACH = 'input[type="file"]:not([webkitdirectory])'


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


def capture(page, name):
    if os.environ.get("RUNNER_ARCH") != "X64":
        return
    assert urlparse(page.url).path in ("/", "/uploads", "/requests")
    assert not urlparse(page.url).fragment
    assert not page.locator('input[type="password"]:visible, [aria-label="Share this link"]').count()
    page.evaluate("document.fonts.ready")
    page.mouse.move(4, 4)
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(650)
    Path("demo-views").mkdir(exist_ok=True)
    page.screenshot(path=f"demo-views/{name}.png", full_page=True, animations="disabled", caret="hide")


def link(page, origin, kind, label="Share this link"):
    value = page.get_by_label(label, exact=True)
    expect(value).to_be_visible()
    url = value.text_content().strip()
    assert url.startswith(f"{origin}/{kind}/") and urlparse(url).fragment
    return url


def create(page, origin, folder):
    print("Sharing a file")
    page.locator(ATTACH).set_input_files({"name": NAME, "mimeType": "application/gpx+xml", "buffer": PAYLOAD})
    expect(button(page, "Encrypt and upload")).to_be_enabled()
    capture(page, "file")
    button(page, "Encrypt and upload").click()
    shared = link(page, origin, "file")
    print("Sharing a one-time note")
    page.goto("/")
    page.get_by_role("tab", name=re.compile("^Note")).click()
    page.get_by_role("button", name=re.compile("^Text")).click()
    editor = page.get_by_role("region", name="Text").last
    editor.get_by_role("textbox", name="Text").fill(TEXT)
    page.get_by_role("button", name=re.compile(r"^(\d+|Unlimited) views?$|^Burn after reading$")).click()
    page.get_by_role("radiogroup", name="How many views?").get_by_role("radio", name="1", exact=True).click()
    capture(page, "note")
    button(page, "Encrypt and share").click()
    note = link(page, origin, "note")
    page.goto("/uploads")
    expect(page.get_by_text(NAME, exact=True)).to_be_visible()
    expect(page.get_by_text("Text Note", exact=True)).to_be_visible()
    capture(page, "links")
    print("Creating a request")
    page.goto("/requests")
    page.get_by_label("What do you need? (optional)").fill("Photos from the coastal walk")
    capture(page, "request")
    button(page, "Create request").click()
    upload = link(page, origin, "request", "Upload link")
    inbox = link(page, origin, "inbox", "Your inbox link")
    (folder / "test-links.json").write_text(json.dumps([shared, note, upload, inbox]))


def receive(owner, guest, folder):
    shared, note, upload, inbox = json.loads((folder / "test-links.json").read_text())
    print("Opening the file as a guest after restart")
    guest.goto(shared)
    with guest.expect_download() as pending:
        button(guest, "Download").click()
    item = pending.value
    assert item.suggested_filename == NAME and item.path().read_bytes() == PAYLOAD
    expect(guest.get_by_text("Download complete!", exact=True)).to_be_visible()
    print("Reading the note once")
    guest.goto(note)
    button(guest, "View note").click()
    expect(guest.get_by_text(TEXT)).to_be_visible()
    guest.goto(note)
    expect(guest.get_by_text("View limit reached")).to_be_visible()
    expect(guest.get_by_text(TEXT)).to_have_count(0)
    print("Replying to a request as a guest")
    guest.goto(upload)
    guest.locator(ATTACH).set_input_files({"name": "Pier.txt", "mimeType": "text/plain", "buffer": b"South pier"})
    button(guest, "Encrypt and send").click()
    expect(guest.get_by_text("Delivered", exact=True)).to_be_visible()
    owner.goto(inbox)
    row = owner.get_by_role("listitem").filter(has_text="Pier.txt").filter(has_not=owner.get_by_role("listitem"))
    with owner.expect_download() as result:
        button(row, "Download").click()
    assert result.value.path().read_bytes() == b"South pier"


def main():
    domain, phase, tmp = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    password = sys.stdin.readline().strip()
    base = "https://" + domain
    origin = base + ":18963"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])

        def session():
            ctx = browser.new_context(base_url=origin, locale="en-US", color_scheme="dark",
                                      viewport={"width": 1350, "height": 780}, device_scale_factor=1.5)
            ctx.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
            ctx.set_default_timeout(45000)
            return ctx

        guest = session()
        for path in ("/", "/uploads", "/requests", "/inbox/ci", "/api/inbox/ci", "/api/upload/ws",
                     "/api/upload/init", "/api/upload", "/api/note", "/api/request", "/api/request/limit"):
            call = guest.request.post if path in ("/api/upload/init", "/api/upload", "/api/note", "/api/request") else guest.request.get
            result = call(path, max_redirects=0)
            assert result.status in (301, 302, 303, 307, 308) and "/app-auth" in result.headers["location"], path
        print("Verified guest restrictions")
        ctx = session()
        api = ctx.request
        assert api.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(password)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && !!crypto.subtle && location.origin") == origin
        assert api.get("/api/health").ok
        config = api.get("/api/config").json()
        assert config["fileRequestsEnabled"] and sorted(config["enabledServices"]) == ["file", "note"]
        if phase == "share":
            create(page, origin, Path(tmp))
        else:
            receive(page, guest.new_page(), Path(tmp))
        browser.close()


if __name__ == "__main__":
    main()
