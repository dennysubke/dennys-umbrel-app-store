"""Exercise the editor and its relay through the same address the user opens."""
import os
import sys
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader

ORIGIN = os.environ["EDENTEXT_ORIGIN"]
DASHBOARD = os.environ.get("EDENTEXT_DASHBOARD")
FILES = Path(os.environ["RUNNER_TEMP"])
TITLE = "Winter planting notes"
REVISION = "Bring the seed trays indoors."
EDITOR = ".tiptap-host .tiptap"


def new_page(browser):
    context = browser.new_context(locale="en-US", viewport={"width": 1400, "height": 860})
    if DASHBOARD:
        for path in ("/", "/relay/health"):
            assert context.request.get(ORIGIN + path, max_redirects=0).status in {302, 303, 307, 308, 401, 403}
        login = context.request.post(DASHBOARD + "/trpc/user.login",
                                     data={"password": "disposable-edentext-host"}, headers={"Origin": DASHBOARD})
        assert login.ok, login.status
    assert context.request.get(ORIGIN + "/relay/health").text() == "ok"
    page = context.new_page()
    page.set_default_timeout(30_000)
    return page


def file_action(page, command):
    page.locator(".ribbon-tab-file").click()
    page.locator(f'.ribbon [data-cmd="{command}"]').click()


def save_files(page):
    for kind, member in (("docx", "word/document.xml"), ("odt", "content.xml")):
        file_action(page, "saveAs" + kind.capitalize())
        dialog = page.locator("dialog[open]")
        dialog.locator("input").fill("Planting notes")
        with page.expect_download() as downloaded:
            dialog.locator("button.primary").click()
        target = FILES / downloaded.value.suggested_filename
        assert target.name == "Planting notes." + kind, target.name
        downloaded.value.save_as(target)
        with ZipFile(target) as archive:
            text = "".join(ElementTree.fromstring(archive.read(member)).itertext())
            assert TITLE in text and REVISION in text, text

    with page.expect_download(timeout=60_000) as downloaded:
        file_action(page, "rasterPdf")
    pdf = downloaded.value.path()
    pages = PdfReader(pdf).pages
    assert len(pages) == 1 and pages[0].images, "Expected a rendered, single-page PDF"


def open_session(page):
    file_action(page, "collab")
    dialog = page.locator("dialog[open]")
    dialog.locator('[data-field="collabName"]').fill("Mira")
    dialog.locator('[data-cmd="collabStart"]').click()
    expect(dialog.locator('[data-status="live"]')).to_be_visible(timeout=30_000)
    edit = dialog.locator('[data-link="edit"] input').input_value()
    view = dialog.locator('[data-link="view"] input').input_value()
    assert edit.startswith(ORIGIN + "/#") and view.startswith(ORIGIN + "/#") and edit != view
    dialog.locator(".actions .primary").click()
    return edit, view


def join(browser, link, name):
    page = new_page(browser)
    page.goto(link)
    dialog = page.locator("dialog[open]")
    dialog.locator('[data-field="collabName"]').fill(name)
    dialog.locator('[data-cmd="collabJoin"]').click()
    expect(page.locator(".collab-btn")).to_have_attribute("data-status", "live", timeout=30_000)
    expect(page.locator(EDITOR)).to_contain_text(TITLE, timeout=30_000)
    return page


def create(browser):
    owner = new_page(browser)
    owner.goto(ORIGIN)
    assert owner.evaluate("isSecureContext")
    editor = owner.locator(EDITOR)
    editor.click()
    owner.keyboard.insert_text(TITLE)
    edit_link, view_link = open_session(owner)
    guest = join(browser, edit_link, "Robin")
    guest_editor = guest.locator(EDITOR)
    expect(guest_editor).to_have_attribute("contenteditable", "true")
    guest_editor.get_by_text(TITLE, exact=True).click()
    guest_editor.press("Control+End")
    guest_editor.press("Enter")
    guest_editor.press_sequentially(REVISION)
    expect(guest_editor).to_contain_text(REVISION)
    expect(editor).to_contain_text(REVISION, timeout=30_000)
    reader = join(browser, view_link, "Alex")
    expect(reader.locator(EDITOR)).to_contain_text(REVISION)
    expect(reader.locator(EDITOR)).to_have_attribute("contenteditable", "false")
    save_files(owner)
    print("Two editors synchronized, the reader received both paragraphs, and DOCX, ODT and PDF exported.")


def reopen(browser):
    for kind in ("docx", "odt"):
        page = new_page(browser)
        page.goto(ORIGIN)
        with page.expect_file_chooser() as picker:
            file_action(page, "open")
        picker.value.set_files(FILES / ("Planting notes." + kind))
        editor = page.locator(EDITOR)
        expect(editor).to_contain_text(TITLE)
        expect(editor).to_contain_text(REVISION)
        page.reload()
        expect(page.locator(EDITOR)).to_contain_text(REVISION)
        page.context.close()
    print("Both downloaded formats reopened after restart and survived a browser reload.")


if __name__ == "__main__":
    with sync_playwright() as pw:
        # Exercise the user-facing download and upload paths on browsers without native file pickers.
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"),
                                     args=["--disable-blink-features=FileSystemAccessLocal"])
        if sys.argv[1] == "create":
            create(browser)
        elif sys.argv[1] == "reopen":
            reopen(browser)
        else:
            raise ValueError(sys.argv[1])
        browser.close()
