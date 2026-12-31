"""Use the published catalog, editor and download buttons through Umbrel."""
import os
import re
import sys
import time
from urllib.parse import urlparse
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright


def verify(page, origin):
    errors, external = [], []
    page.on("pageerror", lambda err: errors.append(str(err)))

    def local_only(route):
        url = urlparse(route.request.url)
        if url.scheme in ("https", "http") and url.netloc != urlparse(origin).netloc:
            external.append(url.hostname)
            route.abort()
        else:
            # Let the first gallery paint before its URL helper is available.
            if url.path == "/studio.js":
                time.sleep(0.35)
            route.fallback()

    page.route("**/*", local_only)
    page.goto("/", wait_until="domcontentloaded")
    expect(page.locator("#total")).to_contain_text("133")
    expect(page.locator("#activity")).to_be_hidden()
    catalog = page.request.get("/templates.json").json()["templates"]
    assert len(catalog) == len({row["id"] for row in catalog}) == 133
    page.wait_for_function("""() => {
        if (document.querySelectorAll('#grid article').length === 133) return true
        window.scrollTo(0, document.documentElement.scrollHeight)
        return false
    }""", polling=125, timeout=18000)
    print("Verified lazy loading of all 133 designs with delayed editor scripts")
    assert page.request.get("/LICENSE.txt").ok
    assert page.request.get("/CC-BY-4.0.txt").ok
    assert page.request.get("/calendars/blueprint-21/").ok
    page.goto("/index.html#design=blueprint-21")
    expect(page.locator("#name")).to_have_text("Blueprint 21")
    page.locator("#language").select_option("de")
    page.locator("#size").select_option("a4")
    page.wait_for_function("() => location.hash.includes('lang=de') && location.hash.includes('size=a4')")
    page.locator("#keep").click()
    expect(page.locator("#keep")).to_contain_text("Saved")
    page.reload()
    expect(page.locator("#language")).to_have_value("de")
    expect(page.locator("#keep")).to_contain_text("Saved")
    page.wait_for_function("""() => {
        const img = document.querySelector('#large')
        return img && img.complete && img.naturalWidth > 0 && img.src.startsWith('blob:')
    }""")
    for selector in ("#pdf", "#single"):
        with page.expect_download(timeout=45000) as pending:
            page.locator(selector).click()
        data = pending.value.path().read_bytes()
        if selector == "#pdf":
            assert data.startswith(b"%PDF-") and b"%%EOF" in data[-128:]
        else:
            assert ElementTree.fromstring(data).tag.endswith("svg")
        print("Verified", pending.value.suggested_filename, len(data), "bytes")
    page.goto("/index.html#design=dot-grid-metric")
    expect(page.locator("#name")).to_contain_text("Dot grid")
    with page.expect_download(timeout=45000) as pending:
        page.locator("#pdf").click()
    assert pending.value.path().read_bytes().startswith(b"%PDF-")
    assert not errors and not external, (errors, external)


def main():
    domain, phase = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    password = sys.stdin.read()
    base = "https://" + domain
    origin = base + ":20271"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
        api = ctx.request
        for path in ("/", "/templates.json", "/blueprint-21/art.js"):
            redirect = api.get(path, max_redirects=0)
            assert redirect.status in (301, 302, 303, 307, 308) and "/app-auth" in redirect.headers["location"]
        assert api.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(password)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify(page, origin)
        print("Verified catalog, bookmarks and local downloads after", phase)
        browser.close()


if __name__ == "__main__":
    main()
