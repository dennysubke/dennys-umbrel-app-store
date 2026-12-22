"""Check the real editor through the Umbrel HTTPS gateway."""
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28408"
password = sys.stdin.read()
record = Path(fixture) / "address.txt"
expect.set_options(timeout=30000)


def edit(page, editor, words):
    with page.expect_response(lambda r: r.url == origin + "/api/documents"
                              and r.request.method == "POST", timeout=25000) as response:
        editor.press_sequentially(words, delay=20)
    saved = response.value
    assert saved.ok and saved.json()["status"] == "saved", saved.status


def verify(page):
    editor = page.locator(".editor-input")
    page.wait_for_function("() => !!document.querySelector('.editor-input')?.__lexicalEditor")
    if phase == "install":
        slug = urlparse(page.url).path
        assert re.fullmatch(r"/[^/]+", slug) and slug != "/info"
        record.write_text(slug)
        editor.click()
        edit(page, editor, "# Field notes")
        editor.press("Enter")
        edit(page, editor, "Bring the blue notebook.")
        page.reload()
    else:
        page.goto(record.read_text())
    expect(editor.locator("h1")).to_have_text("Field notes")
    expect(editor).to_contain_text("Bring the blue notebook.")
    expect(page.get_by_role("button", name="Save as PDF")).to_be_visible()
    page.emulate_media(media="print")
    expect(page.locator("nav")).to_be_hidden()
    assert page.pdf().startswith(b"%PDF-")
    page.emulate_media(media="screen")
    page.goto("/info")
    field = page.locator(".address-form-input")
    field.fill(record.read_text()[1:])
    field.press("Enter")
    page.wait_for_url(origin + record.read_text())
    expect(editor).to_contain_text("Bring the blue notebook.")
    print("Verified note and print view on", phase)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    for path in ("/", "/info", "/api/documents"):
        result = context.request.get(path, max_redirects=0)
        assert result.status in (301, 302, 303, 307, 308) and "/app-auth" in result.headers["location"], path
    assert context.request.post(base + "/trpc/user.login", data={"password": password},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(password)
        page.get_by_role("button", name=re.compile("^Open openleaf$", re.I)).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    verify(page)
    browser.close()
