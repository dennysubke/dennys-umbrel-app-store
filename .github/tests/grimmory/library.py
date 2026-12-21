"""Verify the native reader, its library and BookDrop through a real Umbrel install."""
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


TITLE = "The Lantern Room"
PASSAGE = "The lantern keeper opened the shutters at dawn."
PASSWORD = "disposable-grimmory-reader"


def write_epub(path, title):
    container = """<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
    <rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>"""
    package = f"""<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">
    <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">urn:example:{path.stem}</dc:identifier>
    <dc:title>{title}</dc:title><dc:language>en</dc:language><dc:creator>Umbrel Reader</dc:creator>
    <meta property="dcterms:modified">2026-01-01T00:00:00Z</meta></metadata>
    <manifest><item id="page" href="page.xhtml" media-type="application/xhtml+xml"/>
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/></manifest>
    <spine><itemref idref="page"/></spine></package>"""
    with ZipFile(path, "w") as epub:
        epub.writestr("mimetype", "application/epub+zip")
        epub.writestr("META-INF/container.xml", container)
        epub.writestr("book.opf", package)
        epub.writestr("nav.xhtml", '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc"><ol><li><a href="page.xhtml">Chapter One</a></li></ol></nav></body></html>')
        epub.writestr("page.xhtml", f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>{title}</title></head><body><h1>{title}</h1><p>{PASSAGE}</p></body></html>')


def wait_for(description, check, timeout=100):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        time.sleep(1)
    raise AssertionError(f"Timed out waiting for {description}")


def run(phase, runtime):
    origin = os.environ["GRIMMORY_ORIGIN"]
    dashboard = "https://" + urlsplit(origin).hostname
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(locale="en-US")
        page.set_default_timeout(35_000)
        client = page.request
        # The owner claims the first account. Other readers can sign in directly.
        for path in ("/", "/setup", "/api/v1/setup"):
            response = client.get(origin + path, max_redirects=0)
            assert response.status in (302, 303, 307, 308, 401, 403), (path, response.status)
        assert client.get(origin + "/login", max_redirects=0).ok
        assert client.get(origin + "/api/v1/books").status in (401, 403)
        if phase == "create":
            response = client.post(dashboard + "/trpc/user.login", data={"password": "disposable-grimmory-host"}, headers={"Origin": dashboard})
            assert response.ok, response.status
            page.goto(origin)
            for field, value in {"username": "reader", "name": "Library Reader", "email": "reader@example.invalid", "password": PASSWORD, "confirmPassword": PASSWORD}.items():
                page.locator("#" + field).fill(value)
            page.locator("button[type=submit]").click()
            page.wait_for_url("**/login")
        else:
            page.goto(origin + "/login")
        page.locator("input#username").fill("reader")
        page.locator("input[type=password]").fill(PASSWORD)
        with page.expect_response(lambda r: r.url.endswith("/api/v1/auth/login") and r.request.method == "POST") as login:
            page.locator("button[type=submit]").click()
        assert login.value.ok, login.value.status
        page.wait_for_url("**/dashboard")
        assert page.evaluate("window.isSecureContext")
        # Chromium may discard the login response when the dashboard opens.
        token = page.evaluate("localStorage.getItem('accessToken_Internal')")
        assert token, "Grimmory did not save the test reader's session"
        bearer = {"Authorization": "Bearer " + token}

        def read(path):
            result = client.get(origin + path, headers=bearer)
            assert result.ok, (path, result.status)
            return result.json()

        if phase == "create":
            library = {"name": "Reading room", "icon": "book", "iconType": "LUCIDE", "paths": [{"path": "/books"}],
                       "watch": True, "formatPriority": ["EPUB"], "allowedFormats": ["EPUB"],
                       "metadataSource": "EMBEDDED", "organizationMode": "BOOK_PER_FILE"}
            result = client.post(origin + "/api/v1/libraries", data=library, headers=bearer)
            assert result.ok, (result.status, result.text()[:300])
        assert any(item["name"] == "Reading room" for item in read("/api/v1/libraries"))
        book = wait_for("the indexed EPUB", lambda: next((b for b in read("/api/v1/books") if b.get("metadata", {}).get("title") == TITLE or b.get("title") == TITLE), None))
        wait_for("the BookDrop inbox", lambda: any(f["fileName"] == "almanac.epub" for f in read("/api/v1/bookdrop/files?status=pending")["content"]))
        download = client.get(f"{origin}/api/v1/books/{book['id']}/download", headers=bearer)
        assert download.ok and download.body() == (runtime / "lantern.epub").read_bytes()
        page.goto(f"{origin}/ebook-reader/book/{book['id']}")
        wait_for("the EPUB passage in the browser reader", lambda: any(frame.get_by_text(PASSAGE, exact=True).count() for frame in page.frames))
        print(f"{phase}: read the EPUB, verified its original bytes and checked BookDrop")
        browser.close()


if __name__ == "__main__":
    temp = Path(os.environ["RUNNER_TEMP"])
    if sys.argv[1] == "fixtures":
        write_epub(temp / "lantern.epub", TITLE)
        write_epub(temp / "almanac.epub", "A Small Almanac")
    else:
        run(sys.argv[1], temp)
