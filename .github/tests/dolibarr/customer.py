import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import expect, sync_playwright

origin = os.environ["DOLIBARR_ORIGIN"]
state = Path(os.environ["RUNNER_TEMP"]) / "dolibarr"
credentials = json.loads((state / "credentials.json").read_text())
customer = "Harbour Studio"
filename = "project-brief.txt"
payload = b"Harbour Studio requests a quote for two desks.\n"

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(locale="en-US", base_url=origin)
    page.goto("/")
    page.locator("#username").fill(credentials["defaultUsername"])
    page.locator("#password").fill(credentials["defaultPassword"])
    page.locator("#login input[type=submit]").click()
    expect(page.locator("#password")).to_have_count(0)

    if sys.argv[1] == "create":
        page.goto("/societe/card.php?action=create&type=c")
        page.locator("#name").fill(customer)
        page.locator("#customerinput").check()
        code = page.locator("#customer_code")
        if code.is_visible() and code.is_editable() and not code.input_value():
            code.fill("HARB-001")
        with page.expect_response(
            lambda response: response.request.method == "POST" and "/societe/card.php" in response.url
        ) as create:
            page.locator("form").filter(has=page.locator("#name")).locator(".button-save").click()
        result = create.value
        location = result.headers.get("location", "")
        match = re.search(r"[?&](?:socid|id)=(\d+)", location)
        if result.status not in (302, 303) or not match:
            messages = page.locator(".error, .jnotify-message, .warning").all_inner_texts()
            raise AssertionError(f"Customer creation returned {result.status}: {messages}")
        customer_id = match.group(1)
        (state / "customer-id").write_text(customer_id)
        page.goto(f"/societe/document.php?socid={customer_id}")
        upload = page.locator('.divattachnewfile input[type="file"]')
        if not upload.is_visible():
            page.locator('a[href*="divattachnewfile"]').click()
        upload.set_input_files(
            {"name": filename, "mimeType": "text/plain", "buffer": payload}
        )
        page.locator('input[name="sendit"]').click()
    else:
        customer_id = (state / "customer-id").read_text()
        page.goto(f"/societe/card.php?socid={customer_id}")
        expect(page.locator("body")).to_contain_text(customer)
        page.goto(f"/societe/document.php?socid={customer_id}")

    attachment = page.locator('a[href*="document.php"][href*="project-brief.txt"]').first
    expect(attachment).to_be_attached()
    download = page.request.get(urljoin(origin, attachment.get_attribute("href")))
    assert download.ok and download.body() == payload
    browser.close()
