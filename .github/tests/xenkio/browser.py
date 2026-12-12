"""Test the secure browser features and inspect a PDF produced without a network."""
import os
from io import BytesIO

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader, PdfWriter

origin = os.environ["XENKIO_ORIGIN"]
dashboard = os.getenv("XENKIO_DASHBOARD")


def document(name, width):
    writer = PdfWriter()
    writer.add_blank_page(width=width, height=640)
    stream = BytesIO()
    writer.write(stream)
    return {"name": name, "mimeType": "application/pdf", "buffer": stream.getvalue()}


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    context = browser.new_context(locale="en-US")
    if dashboard:
        for path in ("/", "/tools/merge-pdf", "/pdf.worker.min.mjs"):
            assert context.request.get(origin + path, max_redirects=0).status == 302
        login = context.request.post(dashboard + "/trpc/user.login",
                                     data={"password": "disposable-xenkio-host"},
                                     headers={"Origin": dashboard})
        assert login.ok, login.status

    page = context.new_page()
    page.goto(origin + "/")
    expect(page.get_by_role("heading", level=1)).to_contain_text("Your files stay")
    page.goto(origin + "/tools/video-compressor")
    assert page.evaluate("window.isSecureContext && window.crossOriginIsolated")
    page.goto(origin + "/tools/merge-pdf", wait_until="networkidle")
    page.locator('input[type="file"]').set_input_files([
        document("cover.pdf", 310), document("notes.pdf", 490)
    ])
    previews = page.locator('img[alt^="Preview of "]')
    expect(previews).to_have_count(2, timeout=30000)
    page.get_by_role("button", name="Rotate notes.pdf", exact=True).click()
    expect(page.get_by_text("90°", exact=True)).to_be_visible()
    expect(previews).to_have_count(2, timeout=30000)
    page.locator("#merge-filename").fill("booklet")
    context.set_offline(True)
    with page.expect_download() as downloaded:
        page.get_by_role("button", name="Merge PDF", exact=True).click()
    assert downloaded.value.suggested_filename == "booklet.pdf"
    pages = PdfReader(downloaded.value.path()).pages
    assert [(p.mediabox.width, p.rotation) for p in pages] == [(310, 0), (490, 90)]
    print("Verified secure context, video isolation, previews and offline PDF merge with rotation.")
    browser.close()
