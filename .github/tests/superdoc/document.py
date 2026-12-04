"""Round-trip a Word document through the authenticated SuperDoc UI."""
import os
import sys
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

from docx import Document
from lxml import etree
from playwright.sync_api import expect, sync_playwright


def source_file():
    document = Document()
    paragraph = document.add_paragraph()
    anchor = paragraph.add_run("Original field notes")
    document.add_comment(anchor, text="Keep the original description.", author="Reviewer", initials="R")
    document.add_table(rows=1, cols=1).cell(0, 0).text = "Sample table cell"
    target = BytesIO()
    document.save(target)
    return target.getvalue()


def open_file(page, name, data):
    with page.expect_file_chooser() as picker:
        page.get_by_role("button", name="Open DOCX").click()
    picker.value.set_files({"name": name, "mimeType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "buffer": data})
    expect(page.locator("#filename")).to_have_text(name)
    expect(page.get_by_role("button", name="Download DOCX")).to_be_enabled()


def download(page):
    with page.expect_download() as downloading:
        page.get_by_role("button", name="Download DOCX").click()
    result = downloading.value
    assert result.suggested_filename == "Field notes.docx", result.suggested_filename
    return result.path().read_bytes()


def verify(data):
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with ZipFile(BytesIO(data)) as archive:
        body = etree.fromstring(archive.read("word/document.xml"))
        comments = etree.fromstring(archive.read("word/comments.xml"))
    text = "".join(body.xpath("//w:t/text()", namespaces=ns))
    assert "Original field notes" in text, text
    assert "Sample table cell" in body.xpath("//w:tbl//w:t/text()", namespaces=ns)
    assert "Keep the original description." in "".join(comments.xpath("//w:t/text()", namespaces=ns))
    assert "New observation. " in "".join(body.xpath("//w:ins//w:t/text()", namespaces=ns)), text


def exercise(page, phase, origin, state):
    if phase == "reopen":
        page.set_viewport_size({"width": 390, "height": 844})
    page.goto(origin)
    expect(page.get_by_role("button", name="Download DOCX")).to_be_enabled()
    assert page.evaluate("window.isSecureContext")
    if phase == "create":
        open_file(page, "Field notes.docx", source_file())
        page.get_by_role("button", name="Document mode").click()
        page.get_by_text("Suggesting", exact=True).last.click()
        page.locator("textarea.ts-ime").focus()
        page.keyboard.press("Control+Home")
        page.keyboard.type("New observation. ")
        expect(page.locator("#status")).to_have_text("Unsaved changes")
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.get_by_role("button", name="New", exact=True).click()
        expect(page.locator("#filename")).to_have_text("Field notes.docx")
        data = download(page)
        verify(data)
        state.write_bytes(data)
        page.get_by_role("button", name="New", exact=True).click()
        expect(page.locator("#filename")).to_have_text("Untitled.docx")
    else:
        open_file(page, "Field notes.docx", state.read_bytes())
        # The imported page and the file actions must fit the phone viewport.
        page.wait_for_function("""() => document.documentElement.scrollWidth <= innerWidth &&
            document.querySelector('.ts-page')?.getBoundingClientRect().width <= innerWidth + 4""")
        verify(download(page))


if __name__ == "__main__":
    origin = os.environ["SUPERDOC_ORIGIN"]
    state = Path(os.environ["RUNNER_TEMP"]) / "superdoc-roundtrip.docx"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(locale="en-US")
        page.set_default_timeout(45000)
        if os.environ.get("SUPERDOC_DASHBOARD"):
            dashboard = os.environ["SUPERDOC_DASHBOARD"]
            for path in ("/", "/runtime/engine/dist-cdn/manifest.json"):
                assert page.request.get(origin + path, max_redirects=0).status in {302, 303, 307, 308, 401, 403}
            response = page.request.post(dashboard + "/trpc/user.login", data={"password": "disposable-superdoc-host"}, headers={"Origin": dashboard})
            assert response.ok, response.status
        outside = []
        def check_request(request):
            url = urlsplit(request.url)
            if url.scheme in {"http", "https"} and url.netloc != urlsplit(origin).netloc:
                outside.append(request.url)
        page.on("request", check_request)
        exercise(page, sys.argv[1], origin, state)
        assert not outside, outside
        browser.close()
