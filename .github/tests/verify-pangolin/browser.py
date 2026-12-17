"""Use the first-run form and exercise the Next.js login action through Umbrel."""
import os
import json
import re
import sys

from playwright.sync_api import sync_playwright

dashboard = f"https://{sys.argv[1]}"
origin = f"{dashboard}:18972"
fields = json.load(sys.stdin)
fields["confirmPassword"] = fields["password"]

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    api = context.request
    assert api.post(dashboard + "/trpc/user.login",
                    headers={"Origin": dashboard},
                    data={"password": os.environ["TEST_PASSWORD"]}).ok
    page = context.new_page()
    page.goto("/")
    page.locator("input[name=setupToken]").wait_for()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    for field, value in fields.items():
        page.locator(f"input[name={field}]").fill(value)
    with page.expect_response("**/auth/set-server-admin") as result:
        page.locator("button[type=submit]").first.click()
    assert result.value.ok
    page.wait_for_url("**/auth/login*")
    page.locator("input[name=email]").fill(fields["email"])
    page.locator("input[name=password]").fill(fields["password"])
    page.locator("button[type=submit]").first.click()
    page.wait_for_url(re.compile(r"/setup(\?|$)"))
    session = next(c for c in context.cookies(origin) if c["name"] == "pangolin_session")
    assert session["secure"] and session["httpOnly"]
    assert api.get("/api/v1/user", headers={"Origin": origin, "X-CSRF-Token": "x-csrf-protection"}).json()["data"]["serverAdmin"]
    print("Verified setup, sign-in and a Secure, HttpOnly session through the Umbrel dashboard")
    browser.close()
