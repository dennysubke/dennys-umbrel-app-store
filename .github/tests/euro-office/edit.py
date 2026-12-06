"""Edit through the public HTTPS editor and verify the saved Nextcloud original."""
import io
import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse

import requests
from docx import Document
from playwright.sync_api import sync_playwright

fixture = Path(os.environ["RUNNER_TEMP"]) / "euro-office"
host = (fixture / "domain").read_text().strip()
password = (fixture / "nextcloud-password").read_text().strip()
origin = f"https://{host}:8081"
dav = origin + "/remote.php/dav/files/umbrel/euro-office-store-test.docx"
client = requests.Session()
client.trust_env = False
client.verify = str(fixture / "ca.crt")
client.auth = ("umbrel", password)
source = Document()
source.add_paragraph("Nextcloud round trip")
stream = io.BytesIO()
source.save(stream)
upload = client.put(dav, data=stream.getvalue(), timeout=30)
upload.raise_for_status()
file_id = re.match(r"[0-9]+", upload.headers["OC-FileId"]).group()
marker = "EuroOfficeSaved42"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(ignore_https_errors=True, viewport={"width": 1480, "height": 960})
    page.goto(origin + "/login", wait_until="domcontentloaded")
    page.locator('input[name="user"]').fill("umbrel")
    page.locator('input[name="password"]').fill(password)
    page.locator('input[name="password"]').press("Enter")
    page.wait_for_url(lambda url: "/login" not in url, timeout=60000)
    page.goto(origin + "/index.php/apps/eurooffice/" + file_id, wait_until="domcontentloaded")
    frame = page.frame_locator('iframe[name="frameEditor"]')
    editor = frame.locator("#editor_sdk")
    editor.wait_for(timeout=90000)
    frame.locator("#loading-mask").wait_for(state="hidden", timeout=90000)
    assert any(urlparse(f.url).port == 9981 for f in page.frames)
    editor.click()
    page.keyboard.press("Control+End")
    page.keyboard.press("End")
    page.keyboard.type(" " + marker, delay=35)
    frame.locator("#slot-btn-undo button:not(.disabled)").first.wait_for(timeout=30000)
    page.keyboard.press("Control+s")
    page.wait_for_timeout(2000)
    browser.close()

for _ in range(90):
    response = client.get(dav, headers={"Cache-Control": "no-cache"}, timeout=20)
    response.raise_for_status()
    paragraphs = Document(io.BytesIO(response.content)).paragraphs
    if marker in "\n".join(p.text for p in paragraphs):
        print("Read the browser edit back from the original Nextcloud DOCX over WebDAV.")
        break
    time.sleep(2)
else:
    raise AssertionError("The edited text did not reach the Nextcloud file.")
