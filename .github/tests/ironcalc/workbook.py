"""Exercise Excel conversion, browser storage and shared snapshots through Umbrel."""
import io
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from openpyxl import Workbook, load_workbook
from playwright.sync_api import expect, sync_playwright


def import_workbook(page, origin):
    sample = Workbook()
    sheet = sample.active
    sheet.title = "Hours"
    sheet.append([12, "First shift"])
    sheet.append([8, "Second shift"])
    sheet.append(["=SUM(A1:A2)", "Total hours"])
    source = io.BytesIO()
    sample.save(source)
    page.goto(origin)
    with page.expect_file_chooser() as picker:
        page.get_by_role("button", name="Import .xlsx").click()
    picker.value.set_files({"name": "Shift hours.xlsx", "mimeType": "application/octet-stream", "buffer": source.getvalue()})
    expect(page.get_by_role("tab", name=re.compile("Hours"))).to_be_visible()
    # Change the first shift in the grid and let IronCalc recalculate the total.
    page.locator(".ic-worksheet-cell-outline").click()
    page.keyboard.type("14")
    page.keyboard.press("Enter")


def check_download(page):
    page.get_by_role("button", name="File", exact=True).click()
    with page.expect_download() as downloading:
        page.get_by_text("Download (.xlsx)", exact=True).click()
    download = downloading.value.path()
    with download.open("rb") as file:
        sheet = load_workbook(file)["Hours"]
        assert sheet["A3"].value == "=SUM(A1:A2)" and sheet["B3"].value == "Total hours"
        assert sheet["A1"].value == 14 and sheet["A2"].value == 8, (sheet["A1"].value, sheet["A2"].value)
    with download.open("rb") as file:
        total = load_workbook(file, data_only=True)["Hours"]["A3"].value
        assert total == 22, total


def exercise(page, phase, origin, state):
    if phase == "create":
        import_workbook(page, origin)
        check_download(page)
        page.get_by_role("button", name="Share", exact=True).click()
        link = page.get_by_role("dialog").get_by_role("textbox")
        expect(link).to_have_value(re.compile(re.escape(origin) + r"/\?model=[^\s&#]+$"))
        state.write_text(link.input_value())
        shared_id = link.input_value().split("?model=", 1)[1]
        snapshot = page.request.get(f"{origin}/api/model/{shared_id}")
        assert snapshot.ok
        # Wait until autosave commits these exact bytes before reloading the editor.
        page.evaluate("""async expected => {
            const open = indexedDB.open('ironcalc');
            const db = await new Promise(resolve => open.onsuccess = () => resolve(open.result));
            try {
                const deadline = Date.now() + 15000;
                while (Date.now() < deadline) {
                    const read = db.transaction('workbook_bytes').objectStore('workbook_bytes')
                        .get(localStorage.getItem('selected'));
                    const bytes = await new Promise(resolve => read.onsuccess = () => resolve(read.result));
                    if (bytes?.length === expected.length && bytes.every((v, i) => v === expected[i])) return;
                    await new Promise(resolve => setTimeout(resolve, 100));
                }
                throw new Error('The edited workbook was not saved to browser storage.');
            } finally {
                db.close();
            }
        }""", list(snapshot.body()))
        page.reload()
        expect(page.get_by_role("tab", name=re.compile("Hours"))).to_be_visible()
        check_download(page)
    else:
        page.goto(state.read_text())
        expect(page.get_by_role("tab", name=re.compile("Hours"))).to_be_visible()
        page.get_by_role("button", name="Save a copy").click()
        check_download(page)


def main():
    phase = sys.argv[1]
    origin = os.environ["IRONCALC_ORIGIN"]
    dashboard = "https://" + urlsplit(origin).hostname
    state = Path(os.environ["RUNNER_TEMP"]) / "ironcalc-share-url"
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(locale="en-US", timezone_id="UTC")
        page.set_default_timeout(30_000)
        client = page.request
        for path in ("/", "/api/model/example"):
            assert client.get(origin + path, max_redirects=0).status in {302, 303, 307, 308, 401, 403}
        login = client.post(dashboard + "/trpc/user.login", data={"password": "disposable-ironcalc-host"}, headers={"Origin": dashboard})
        assert login.ok, login.status
        assert client.get(origin + "/api/list").status == 404
        assert client.get(origin + "/models/invoice.ic").ok
        exercise(page, phase, origin, state)
        assert page.evaluate("window.isSecureContext")
        browser.close()


if __name__ == "__main__":
    main()
