"""Round-trip a Writer document through Nextcloud, the Umbrel HTTPS proxy and CODE."""
import io
import os
import re
import time
import zipfile
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

import requests
from playwright.sync_api import TimeoutError as PlaywrightTimeout, sync_playwright

fixture = Path(os.environ["RUNNER_TEMP"]) / "collabora"
domain = (fixture / "domain").read_text().strip()
origin = f"https://{domain}:8081"
file_url = origin + "/remote.php/dav/files/umbrel/Store-test.odt"
client = requests.Session()
client.trust_env = False
client.verify = str(fixture / "ca.crt")
client.auth = ("umbrel", (fixture / "nextcloud-password").read_text().strip())

source = io.BytesIO()
media = "application/vnd.oasis.opendocument.text"
with zipfile.ZipFile(source, "w") as archive:
    archive.writestr("mimetype", media)
    archive.writestr("META-INF/manifest.xml", f"""<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="{media}"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>""")
    archive.writestr("content.xml", """<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" office:version="1.2"><office:body><office:text><text:p>Umbrel Office</text:p></office:text></office:body></office:document-content>""")
upload = client.put(file_url, data=source.getvalue(), timeout=30)
upload.raise_for_status()
file_id = re.match(r"[0-9]+", upload.headers["OC-FileId"]).group()
response = client.post(origin + "/ocs/v2.php/apps/richdocuments/api/v1/document",
                       params={"format": "json"}, headers={"OCS-APIRequest": "true"},
                       data={"fileId": int(file_id)}, timeout=30)
response.raise_for_status()
direct = response.json()["ocs"]["data"]["url"]
assert urlparse(direct).hostname == domain

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(ignore_https_errors=True)
    ready = []
    def on_socket(socket):
        if urlparse(socket.url).port == 9980:
            socket.on("framereceived", lambda msg: ready.append(True)
                      if isinstance(msg, str) and msg.startswith("status:") else None)
    page.on("websocket", on_socket)
    page.goto(direct, wait_until="domcontentloaded")
    for _ in range(120):
        if ready:
            break
        page.wait_for_timeout(500)
    assert ready, "The editor did not open a document over its public WebSocket"
    editor = next(frame for frame in page.frames if urlparse(frame.url).port == 9980 and "cool.html" in frame.url)
    editor.locator("#map").wait_for(state="visible")
    welcome = editor.frame_locator('iframe[name="iframe-welcome-form"]').locator("#welcome-close")
    try:
        welcome.wait_for(state="visible", timeout=10000)
    except PlaywrightTimeout:
        pass  # The release tour appears only on first use.
    else:
        welcome.click()
        editor.locator(".iframe-welcome-wrap").wait_for(state="hidden")

    entry = editor.locator("div.clipboard").first
    entry.focus()
    entry.press("Control+End")
    entry.press_sequentially(" Verified in Writer", delay=60)
    entry.press("Control+s")
    for _ in range(40):
        saved = client.get(file_url, timeout=15)
        saved.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(saved.content)) as archive:
            document = "".join(ET.fromstring(archive.read("content.xml")).itertext())
        if "Verified in Writer" in document:
            break
        time.sleep(1)
    else:
        raise AssertionError("Nextcloud did not receive the edit from Writer")
    browser.close()
print("Writer opened, edited and saved the Nextcloud file through Umbrel HTTPS.")
