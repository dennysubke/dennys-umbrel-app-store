"""Check the real HTTPS entry point with separate admin and guest browsers."""
from pathlib import Path
import re
import sys
from playwright.sync_api import sync_playwright

domain, phase, directory = sys.argv[1:]
origin = f"https://{domain}:5103"
root = Path(directory)
password = sys.stdin.read().strip()
title = "When can we meet at the boathouse?"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    if phase in ("create", "restart"):
        page = browser.new_page(locale="en-US")
        page.set_default_timeout(20000)
        assert page.goto(origin + "/auth/register").ok
        assert "Registration disabled" in page.locator("body").inner_text()
        assert page.goto(origin + "/auth/login").ok
        page.locator('input[type=email]').fill("admin@eventletter.invalid")
        page.locator('input[type=password]').fill(password if phase == "create" else password + "-updated")
        page.locator('form.auth-panel button.button--cta').click()
        page.wait_for_url(re.compile(re.escape(origin) + r"/(admin/notice)?$"))
        if page.url.endswith("/admin/notice"):
            assert phase == "create"
            page.locator("[data-notice-jump]").click()
            page.locator("[data-notice-ack]").check()
            page.locator("[data-notice-submit]").click()
            page.wait_for_url(origin + "/")
        cookie = next(c for c in page.context.cookies() if c["name"] == "_eventletter_key")
        assert cookie["secure"] and cookie["httpOnly"]
        if phase == "create":
            assert page.goto(origin + "/projects/new").ok
            page.locator('input[name="project[name]"]').fill("Rowing club")
            page.locator('input[name="purposes[]"][value="none"]').check()
            page.locator('button[form="form"]').click()
            page.wait_for_url(re.compile(r"/projects/(?!new$)[^/]+$"))
            project = page.url
            assert page.goto(project + "/events/new").ok
            assert page.goto(project + "/polls/new").ok
            page.locator('input[name="poll[title]"]').fill(title)
            for i, day in enumerate(["2099-03-02", "2099-03-03"]):
                if i:
                    page.locator('button[data-poll-action="add"]').click()
                page.locator(f'input[name="poll[options][{i}][date]"]').fill(day)
            page.locator('button[form="poll-form"][value="show"]').click()
            page.wait_for_url(re.compile(r"/polls/(?!new$)[^/]+$"))
            assert title in page.locator("body").inner_text()
            (root / "poll").write_text(page.url.removeprefix(origin))
            assert page.goto(origin + "/account").ok
            page.locator('input[name="user[current_password]"]').fill(password)
            page.locator('input[name="user[password]"]').fill(password + "-updated")
            page.get_by_role("button", name="Update password", exact=True).click()
            page.get_by_text("New password saved.", exact=True).first.wait_for()
        else:
            assert page.goto(origin + (root / "poll").read_text()).ok
            assert title in page.locator("body").inner_text()
    if phase in ("answer", "restart"):
        guest = browser.new_page(locale="en-US")
        guest.goto(origin + (root / "poll").read_text())
        assert "/auth/login" in guest.url
        link = (root / "guest").read_text().strip()
        assert link.startswith("/p/")
        assert guest.goto(origin + link).ok
        assert "/p/r/" in guest.url and title in guest.locator("body").inner_text()
        if phase == "answer":
            guest.locator('label:has(input[type=radio][value=yes])').first.click()
            guest.locator('label:has(input[type=radio][value=no])').last.click()
            guest.locator('form:has(input[type=radio]) button[type=submit]').click()
        guest.locator("#poll-summary").wait_for()
        assert guest.locator('input[type=radio][value=yes]').first.is_checked()
        assert guest.locator('input[type=radio][value=no]').last.is_checked()
    browser.close()
    print("Verified", phase)
