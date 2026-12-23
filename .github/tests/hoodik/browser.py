"""Install a disposable owner, transfer a file over HTTPS and verify a cold restart."""
import re
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28414"
owner, password = [sys.stdin.readline().strip() for _ in range(2)]
first = phase == "install"
email = "alex@example.com"
expect.set_options(timeout=30000)
filename = "Packing list.txt"
contents = b"Camera, trail map, warm layers and a thermos of tea.\n"


def verify(page):
    if first:
        page.goto("/auth/register")
        page.locator("#email").fill(email)
        page.locator("#password").fill(password)
        page.locator("#confirm_password").fill(password)
        page.get_by_role("button", name="Next").click()
        page.wait_for_url("**/register/key")
        expect(page.locator("#recovery_bundle")).not_to_have_value("")
        page.locator("#i_have_stored_my_private_key").check()
        page.get_by_role("button", name="Next").click()
        page.wait_for_url("**/register/two-factor")
        page.get_by_role("button", name="Skip").click()
    else:
        page.goto("/auth/login")
        page.locator("#email").fill(email)
        page.locator("#password").fill(password)
        page.get_by_role("button", name="Login", exact=True).click()
    page.wait_for_url(origin + "/")
    page.get_by_test_id("connect-app-modal").get_by_role("button", name=re.compile("^(Done|Continue in the browser)$")).click()
    page.locator('[name="create-dir"]').wait_for()
    print("Signed in", phase)
    if first:
        folder = "Route maps"
        page.locator('[name="create-dir"]').click()
        page.locator('input[name="name"]:visible').fill(folder)
        page.get_by_role("button", name="Create", exact=True).click()
        expect(page.get_by_test_id("file-row-" + folder)).to_be_visible()
        page.locator('[name="upload-file-input"]').set_input_files(
            {"name": filename, "mimeType": "text/plain", "buffer": contents})
        page.get_by_test_id("upload-active").wait_for(state="hidden", timeout=60000)
    row = page.get_by_test_id("file-row-" + filename)
    expect(row).to_be_visible()
    expect(page.get_by_test_id("file-row-Route maps")).to_be_visible()
    row.locator('[name="actions-dropdown"]').click()
    with page.expect_download(timeout=60000) as event:
        page.locator('[name="download"]:visible').first.click()
    assert event.value.suggested_filename == filename
    assert event.value.path().read_bytes() == contents
    print("Confirmed the file contents", phase)
    if first:
        row.locator('[name="actions-dropdown"]').click()
        row.get_by_test_id("actions-share-account").click()
        expect(page.get_by_test_id("share-dialog-target")).to_be_visible()
        page.get_by_test_id("sharing-modal-tab-link").click()
        page.get_by_test_id("sharing-link-create").click()
        link = page.locator('input[name="link"]')
        link.wait_for()
        assert "#" in link.input_value()
        assert link.input_value().startswith(origin + "/l/")
        page.get_by_test_id("sharing-modal-close").click()
        print("Created a share link for the HTTPS origin")

    page.get_by_text("Settings", exact=True).first.click()
    reg = page.locator("#allow_register")
    if first:
        expect(reg).to_be_checked()
        page.get_by_text("Allow public registration", exact=True).click()
        with page.expect_response(lambda r: r.request.method == "PUT" and "/api/admin/settings" in r.url) as save:
            page.get_by_role("button", name="Save Settings", exact=True).click()
        assert save.value.ok
    expect(reg).not_to_be_checked()
    print("Confirmed the registration setting", phase)


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=False, args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 860})
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    for path in ("/", "/auth/register", "/api/readiness", "/api/storage"):
        response = context.request.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Hoodik").click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    try:
        verify(page)
    finally:
        browser.close()
