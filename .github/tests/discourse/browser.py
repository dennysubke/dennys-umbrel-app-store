"""Open the persisted conversation in the signed-out Discourse web interface."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

state = Path(os.environ["RUNNER_TEMP"]) / "discourse-test"
origin = (state / "origin").read_text().strip()
topic = (state / "topic").read_text().strip()
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    # The host test separately verifies this gateway's certificate with Umbrel's CA.
    page = browser.new_page(ignore_https_errors=True)
    page.goto(f"{origin}/t/{topic}", wait_until="domcontentloaded")
    page.get_by_role("heading", name="Planning the first community meetup").first.wait_for(timeout=90000)
    page.get_by_text("Saturday afternoon works well for our first meetup.", exact=True).first.wait_for(timeout=60000)
    page.locator("header.d-header").get_by_role("button", name="Log In").click()
    page.locator("#login-account-name").wait_for(timeout=30000)
    browser.close()
