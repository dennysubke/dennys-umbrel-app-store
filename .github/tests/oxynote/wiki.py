"""Exercise the HTTPS login, live editor and persistence through an installed Umbrel."""
import os
import re
import secrets
import sys
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ["RUNNER_TEMP"]) / "oxynote"
origin = (state / "origin").read_text().strip()
password = (state / "password").read_text().strip()
email = "admin@example.com"
creating = sys.argv[1] == "write"
note = "Check the status page before beginning the maintenance window."

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(ignore_https_errors=True, locale="en-US")
    page.set_default_timeout(40000)
    page.goto(origin + "/login")
    page.wait_for_function('"__vue_app__" in (document.getElementById("__nuxt") ?? {})')
    auth = origin + "/auth-realtime/api/auth"
    rejected = page.request.post(auth + "/sign-in/email", headers={"Origin": origin},
                                 data={"email": email, "password": "oxynote-admin-1234"})
    assert rejected.status == 401
    page.get_by_placeholder("Email address").fill(email)
    page.get_by_placeholder("Password", exact=True).fill(password)
    page.get_by_role("button", name="Continue", exact=True).click()
    editor = page.locator(".content-editor .ProseMirror")
    expect(editor).to_be_visible(timeout=50000)

    if creating:
        group = page.locator('[data-sidebar="group"]').filter(
            has=page.locator('[data-sidebar="group-label"]').filter(has_text="Workspace"))
        group.locator('[data-sidebar="group-action"]').click()
        row = group.locator('a[data-sidebar="menu-button"]').filter(has_text="New Page")
        expect(row).to_have_attribute("href", re.compile(r"New-Page-[a-z0-9]{20}$"))
        url = urljoin(origin, row.get_attribute("href"))
        (state / "wiki-url").write_text(url)
        page.goto(url)
        expect(editor).to_have_attribute("contenteditable", "true", timeout=40000)
        editor.click()
        page.keyboard.type(note)
        expect(editor).to_contain_text(note)
        # Read through a second browser context that has no IndexedDB or local editor state.
        reader = browser.new_context(storage_state=page.context.storage_state(), ignore_https_errors=True)
        second = reader.new_page()
        second.goto(url)
        expect(second.locator(".content-editor .ProseMirror")).to_contain_text(note, timeout=40000)
        reader.close()
        changed_password = "Umbrel-" + secrets.token_hex(18)
        changed = page.request.post(auth + "/change-password", headers={"Origin": origin}, data={
            "currentPassword": password, "newPassword": changed_password, "revokeOtherSessions": True,
        })
        assert changed.ok, changed.status
        (state / "password").write_text(changed_password)
    else:
        page.goto((state / "wiki-url").read_text())
        expect(editor).to_contain_text(note, timeout=40000)
    browser.close()
