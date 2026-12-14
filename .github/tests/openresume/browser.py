"""Test local parsing, PDF output and draft isolation using disposable data."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

local = sys.argv[1] == "localhost"
dashboard = f"https://{sys.argv[1]}"
origin = "http://127.0.0.1:4817" if local else dashboard + ":5101"
expect.set_options(timeout=25000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None)
    context = browser.new_context(base_url=origin, viewport={"width": 1440, "height": 900})
    client = context.request
    if not local:
        assert client.get("/", max_redirects=0).status in (302, 303, 307, 308, 401, 403)
        assert client.post(dashboard + "/trpc/user.login",
                           data={"password": sys.stdin.read()}, headers={"Origin": dashboard}).ok

    assert client.get("/LICENSE.txt").ok
    assert client.get("/source.tar.gz").body()[:2] == b"\x1f\x8b"
    assert client.get("/missing.js").status == 404
    assert client.post("/resume-import", data="test").status == 405
    example = client.get("/resume-example/openresume-resume.pdf").body()
    assert example.startswith(b"%PDF-")
    errors, unexpected = [], []
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda r: unexpected.append(r.url[:120]) if r.url.startswith("http") and
            (not r.url.startswith(origin + "/") or r.method != "GET") else None)
    page.goto("/")
    assert page.evaluate("window.isSecureContext")
    page.get_by_role("link", name="Create Resume").click()
    page.wait_for_url("**/resume-import")
    file_input = page.locator("input[type=file]")
    file_input.set_input_files({"name": "sample.pdf", "mimeType": "application/pdf", "buffer": example})
    page.get_by_role("button", name="Import and Continue").click()
    page.wait_for_url("**/resume-builder")
    name = page.locator('input[name="name"]')
    expect(name).to_have_value("John Doe")
    expect(page.locator('input[name="company"]').first).to_have_value("ABC Company")
    name.fill("Morgan Rivers")
    page.get_by_text("A4", exact=True).click()
    page.reload()
    expect(name).to_have_value("Morgan Rivers")
    page.wait_for_function("""() => JSON.parse(localStorage.getItem('open-resume-state'))
                              .settings.documentSize === 'A4'""")
    link = page.get_by_role("link", name="Download Resume")
    expect(link).to_have_attribute("download", "Morgan Rivers - Resume.pdf")
    page.wait_for_selector('a[download][href^="blob:"]')
    with page.expect_download() as download:
        link.click()
    pdf = download.value.path().read_bytes()
    assert pdf.startswith(b"%PDF-") and len(pdf) > 5000
    page.get_by_role("link", name="Parser", exact=True).click()
    expect(page.locator("table").first).to_contain_text("Leo Leopard")
    file_input.set_input_files({"name": "edited.pdf", "mimeType": "application/pdf", "buffer": pdf})
    expect(page.locator("table").first).to_contain_text("Morgan Rivers")
    expect(page.locator("table").first).to_contain_text("ABC Company")
    page.goto("/resume-import")
    page.get_by_role("link", name="Continue where I left off").click()
    expect(name).to_have_value("Morgan Rivers")
    assert not errors and not unexpected, (errors, unexpected)
    browser.close()
    print("Imported a PDF, persisted an edit, exported and parsed the new PDF.", len(pdf), "bytes")
