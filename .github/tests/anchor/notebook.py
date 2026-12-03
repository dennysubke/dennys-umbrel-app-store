"""Check the first account, the web editor and the phone sync API on an installed Umbrel."""
import base64
import os
import secrets
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ["RUNNER_TEMP"]) / "anchor"
origin = (state / "origin").read_text().strip()
creating = sys.argv[1] == "write"
email = "notebook@example.test"
title = "Coastal field notes"
body = "Return to the rock pool at low tide."
image = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0uUAAAAASUVORK5CYII=")
if creating:
    (state / "password").write_text(secrets.token_hex(18))
password = (state / "password").read_text()

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(ignore_https_errors=True, locale="en-US")
    page.set_default_timeout(40000)
    page.goto(origin)
    if creating:
        page.get_by_role("link", name="Create an account").click()
        page.locator('[autocomplete="name"]').fill("Field notebook")
    page.locator('input[type="email"]').fill(email)
    page.locator('input[type="password"]').fill(password)
    page.locator('form button[type="submit"]').click()
    page.wait_for_url("**/notes")
    client = page.request
    assert client.get(origin + "/api/notes").status == 401
    health = client.get(origin + "/api/health").json()
    mobile = {"x-anchor-protocol": str(max(health["protocols"]))}
    session = client.post(origin + "/api/auth/login", headers=mobile, data={"email": email, "password": password})
    assert session.ok and session.json()["user"]["isAdmin"]
    mobile["Authorization"] = "Bearer " + session.json()["access_token"]

    if creating:
        page.get_by_role("link", name="New note", exact=True).first.click()
        page.get_by_role("textbox", name="Title", exact=True).fill(title)
        editor = page.locator(".ql-editor[contenteditable=true]")
        editor.fill(body)
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            response = client.get(origin + "/api/notes", headers=mobile)
            assert response.ok, response.status
            note = next((n for n in response.json() if n["title"] == title and body in (n["content"] or "")), None)
            if note:
                break
            time.sleep(0.5)
        else:
            raise AssertionError("The note entered in the web editor did not reach the server")
        (state / "note").write_text(note["id"])
        attachments = origin + "/api/notes/" + note["id"] + "/attachments"
        upload = client.post(attachments, headers=mobile, multipart={
            "file": {"name": "sample.png", "mimeType": "image/png", "buffer": image},
        })
        assert upload.ok, upload.status
        (state / "attachment").write_text(upload.json()["id"])
    else:
        page.get_by_role("link", name=title, exact=True).click()
        expect(page.get_by_role("textbox", name="Title", exact=True)).to_have_value(title)
        expect(page.locator(".ql-editor")).to_contain_text(body)

    note_id = (state / "note").read_text()
    sync = client.post(origin + "/api/sync", headers=mobile, data={})
    assert sync.ok and any(entry.get("note", {}).get("id") == note_id for entry in sync.json()["entries"])
    url = f"{origin}/api/notes/{note_id}/attachments/{(state / 'attachment').read_text()}"
    assert client.get(url).status == 401
    assert client.get(url, headers=mobile).body() == image
    browser.close()
