"""Exercise the HTTPS setup page, mail transport and local address book."""
import os
import sys

from playwright.sync_api import expect, sync_playwright

origin, phase = sys.argv[1:]
subject = "Roundcube delivery check"
contact = "Umbrel Fixture"
account = "reader@roundcube.test"

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    # The host script validates the Umbrel gateway certificate with its own CA.
    page = browser.new_page(ignore_https_errors=True, locale="en-US", viewport={"width": 1440, "height": 960})
    page.set_default_timeout(20000)
    page.goto(origin)
    if phase == "setup":
        expect(page.get_by_role("heading", name="Connect your mailbox")).to_be_visible()
        expect(page.locator("input[type=password]")).to_have_count(0)
    else:
        page.locator("#rcmloginuser").fill(account)
        page.locator("#rcmloginpwd").fill("fixture-pass")
        page.locator("#rcmloginsubmit").click()
        expect(page.locator("#taskmenu .compose")).to_be_visible()
        page.wait_for_function("window.rcmail?.loaded && !rcmail.busy")
        if phase == "send":
            page.locator("#taskmenu .compose").click()
            recipient = page.locator("#compose_to .recipient-input input")
            recipient.fill(account)
            recipient.press("Enter")
            page.locator("#compose-subject").fill(subject)
            page.locator("#composebody").fill("Sent over authenticated SMTP and retrieved over IMAP.")
            page.locator("#compose-content .send").click()
            page.wait_for_selector("#messagelist", state="attached")
            page.locator("a.refresh").first.click()
        message = page.locator("#messagelist").get_by_text(subject, exact=True)
        expect(message).to_be_visible(timeout=45000)
        page.locator("#taskmenu .contacts").click()
        if phase == "send":
            page.wait_for_function("window.rcmail?.loaded && !rcmail.busy")
            page.locator("#layout-content a.create").click()
            form = page.frame_locator("#contact-frame")
            form.locator("input[name='_firstname']").fill(contact)
            form.get_by_role("button", name="Save").click()
        expect(page.locator("#contacts-table").get_by_text(contact, exact=True)).to_be_visible()
    browser.close()
