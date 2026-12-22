"""Use the self-hosted web client and a fresh browser after an Umbrel restart."""
import json
from pathlib import Path
import re
import secrets
import sys
from playwright.sync_api import expect, sync_playwright

host, phase, folder = sys.argv[1:]
dashboard = "https://" + host
origin = dashboard + ":13042"
fixture = Path(folder)
installation = json.loads((fixture / "details.json").read_text())["credentials"]["password"]
account = fixture / "account"
email = "casey@example.com"
task = "Return the borrowed tripod"
expect.set_options(timeout=60000)


def workspace(page):
    page.wait_for_url("**/calendar*")
    # Release notes can appear in either fresh browser depending on preference sync.
    page.add_locator_handler(page.get_by_role("button", name="OK", exact=True),
                             lambda button: button.click())
    page.locator('a[href="/tasks"]').first.click()
    if phase == "install":
        field = page.get_by_placeholder("Add a task...")
        field.fill(task)
        with page.expect_response(re.compile(r"/api/v1/collection/[^/]+/item/batch/")) as saved:
            field.press("Enter")
        assert saved.value.ok
        assert task.encode() not in saved.value.request.post_data_buffer
    expect(page.get_by_text(task, exact=True)).to_be_visible()
    print("Task visible after", phase)


def exercise(ctx):
    page = ctx.new_page()
    page.set_default_timeout(60000)
    page.goto("/signup" if phase == "install" else "/login", wait_until="networkidle")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if phase == "install":
        account.write_text("Test!" + secrets.token_hex(18) + "7")
    page.locator("#email").fill(email)
    page.locator("#password").fill(account.read_text())
    if phase == "install":
        page.locator("#confirmEmail").fill(email)
        page.locator("#confirmPassword").fill(account.read_text())
        page.locator("#ownerPassword").fill(installation)
        with page.expect_response(origin + "/api/v1/authentication/signup/") as created:
            page.locator('button[type="submit"]').click()
        assert created.value.ok
        page.get_by_role("button", name="Continue for free", exact=True).click()
        page.get_by_role("button", name="Continue", exact=True).click()
        page.get_by_role("checkbox").check()
        page.get_by_role("button", name="Continue to your workspace").click()
    else:
        page.locator('button[type="submit"]').click()
    workspace(page)


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1360, "height": 760})
    client = ctx.request
    for path in ("/", "/signup", "/api/v1/owner/login/", "/api/v1/authentication/signup/"):
        assert client.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403), path
    assert client.get("/api/v1/authentication/is_etebase/", max_redirects=0).status == 200
    assert client.get("/api/v1/collection/", max_redirects=0).status in (401, 403)
    assert client.post("/api/v1/authentication/refresh_session/", max_redirects=0).status in (401, 403)
    assert client.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read()},
                       headers={"Origin": dashboard}).ok
    refused = client.post("/api/v1/owner/login/", headers={"Origin": origin},
                          data={"username": email, "password": "unrelated-fixture-password"})
    assert refused.status == 403
    exercise(ctx)
    browser.close()
