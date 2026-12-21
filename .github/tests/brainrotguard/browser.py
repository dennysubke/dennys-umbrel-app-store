"""Use the real Umbrel login and setup page, without sending anything to Telegram."""
import re
import sys
from playwright.sync_api import expect, sync_playwright

base = "https://" + sys.argv[1]
origin = base + ":28386"
owner, setup = (sys.stdin.readline().strip() for _ in range(2))
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin)
    api = context.request
    response = api.get("/", max_redirects=0, timeout=10000)
    assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"]
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/")
    expect(page.locator("code")).to_have_text(re.compile("BRG-[A-F0-9]{12}"))
    assert page.locator("img").evaluate("img => img.naturalWidth") == 512
    page.locator('[name="password"]').fill(setup)
    page.locator('[name="token"]').fill("deliberately-invalid")
    page.locator('[name="pin"]').fill("0516")
    page.get_by_role("button", name="Connect Telegram").click()
    expect(page.get_by_role("alert")).to_contain_text("Paste the complete token")
    assert setup not in page.content() and "deliberately-invalid" not in page.content()
    browser.close()
    print("Login, HTTPS, setup password and form validation passed")
