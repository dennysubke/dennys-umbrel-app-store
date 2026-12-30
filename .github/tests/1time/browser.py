"""Exercise 1time.io over trusted HTTPS on a disposable Umbrel host."""
import json
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


NOTE = "Please return the studio key before noon."
UPLOAD = b"A recording session\n" * 250_000  # Cross the 4 MiB chunk boundary.
QUESTION = "Which room did we book?"
ANSWER = "Studio B"


def create_link(page, path):
    page.locator('button[type="submit"]').first.click()
    field = page.locator("[data-link-input]")
    expect(field).to_be_visible()
    link = field.input_value()
    origin = page.evaluate("location.origin")
    assert link.startswith(origin + path + "#")
    return link


def recipient(browser, link):
    # A separate profile has no Umbrel cookie and no cached copy of the message.
    ctx = browser.new_context(locale="en-US")
    page = ctx.new_page()
    response = page.goto(link)
    assert response.ok and response.headers["referrer-policy"] == "no-referrer"
    assert page.evaluate("window.isSecureContext")
    return page


def consume_note(browser, link, used=False):
    page = recipient(browser, link)
    page.locator("[data-reveal]").click()
    if used:
        expect(page.locator('[data-state="no-message"]')).to_be_visible()
    else:
        expect(page.locator("[data-decrypted-body]")).to_have_text(NOTE)
    page.context.close()


def verify_sender(page, browser, state):
    page.locator("#secretMessage").fill(NOTE)
    page.locator("#duration").select_option(label="1 hour")
    used = create_link(page, "/v/")
    consume_note(browser, used)
    consume_note(browser, used, used=True)

    page.goto("/")
    page.locator("#secretMessage").fill(NOTE)
    note = create_link(page, "/v/")
    page.goto("/secure-file-sharing/")
    page.locator("input[type=file]").set_input_files({
        "name": "studio.txt", "mimeType": "text/plain", "buffer": UPLOAD,
    })
    file = create_link(page, "/f/")
    state.write_text(json.dumps([used, note, file]))

    page.goto("/request-password-securely/")
    page.locator("[data-passphrase-add]").click()
    page.locator("#request-label").fill(QUESTION)
    request = create_link(page, "/r/")
    page.goto("/my-secrets/")
    guest = recipient(browser, request)
    expect(guest.locator("h1")).to_contain_text(QUESTION)
    guest.locator("#answerMessage").fill(ANSWER)
    guest.locator("[data-send]").click()
    expect(guest.locator('[data-state="sent"]')).to_be_visible()
    guest.context.close()
    page.reload()
    page.get_by_role("link", name="Open", exact=True).click()
    page.locator("[data-reveal]").click()
    expect(page.locator("[data-decrypted-body]")).to_have_text(ANSWER)
    print("Verified one-time reading, upload and an independent guest reply")


def verify_persistence(browser, state):
    used, note, file = json.loads(state.read_text())
    consume_note(browser, used, used=True)
    consume_note(browser, note)
    consume_note(browser, note, used=True)
    guest = recipient(browser, file)
    with guest.expect_download() as download:
        guest.locator("[data-download]").click()
    assert download.value.suggested_filename == "studio.txt"
    assert download.value.path().read_bytes() == UPLOAD
    guest.context.close()
    guest = recipient(browser, file)
    guest.locator("[data-download]").click()
    expect(guest.locator('[data-state="no-message"]')).to_be_visible()
    guest.context.close()
    state.unlink()
    print("Verified persistent links, deletions and byte-for-byte one-time download")


def main():
    domain, phase, fixture = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    owner = sys.stdin.readline().strip()
    base = "https://" + domain
    origin = base + ":8495"
    state = Path(fixture) / "test-links.json"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US")
        api = ctx.request
        for path in ("/", "/my-secrets/", "/api/saveSecret", "/api/saveFile", "/api/request", "/api/burn"):
            method = "POST" if path.startswith("/api/") else "GET"
            r = api.fetch(path, method=method, max_redirects=0)
            assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        expect(page.locator("#secretMessage")).to_be_visible()
        if phase == "install":
            verify_sender(page, browser, state)
        else:
            assert phase == "restart"
            verify_persistence(browser, state)
        browser.close()


if __name__ == "__main__":
    main()
