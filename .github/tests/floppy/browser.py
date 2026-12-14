"""Test Floppy behind the actual Umbrel proxy, with a new browser on each boot."""
import secrets
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

domain, phase, folder = sys.argv[1:]
dashboard = f"https://{domain}"
origin = dashboard + ":18276"
credential = Path(folder) / "test-password"
title = "Friday film night"
expect.set_options(timeout=35000)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin, locale="en-US", timezone_id="UTC")
    client = ctx.request
    for route in ["/", "/accounts/signup/", "/lists", "/api/v1/", "/settings/account"]:
        assert client.get(route, max_redirects=0).status in (302, 303, 307, 308, 401, 403), route
    for provider in ["plex", "jellyfin", "emby"]:
        route = f"/webhook/{provider}/invalid-test-token"
        assert client.get(route, max_redirects=0).status == 405, provider
        assert client.post(route, data={}, max_redirects=0).status == 401, provider
    print("Private pages protected and invalid webhook tokens rejected")
    assert client.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read()},
                       headers={"Origin": dashboard}).ok
    assert client.get("/ping/").json()["status"] == "ok"
    page = ctx.new_page()
    page.goto("/accounts/login/")
    if phase == "install":
        credential.write_text("Z8!" + secrets.token_hex(16))
        page.locator('a[href="/accounts/signup/"]').click()
        page.locator('input[name="username"]').fill("reader")
        for field in ("password1", "password2"):
            page.locator(f'input[name="{field}"]').fill(credential.read_text())
        page.locator('form[action="/accounts/signup/"] button[type="submit"]').first.click()
        page.wait_for_url("**/setup/")
        page.locator('button[name="action"][value="skip"]').click()
        page.wait_for_url(origin + "/")
        print("Created an account through the first-run wizard")
    else:
        page.locator('input[name="login"]').fill("reader")
        page.locator('input[name="password"]').fill(credential.read_text())
        page.locator('form[action="/accounts/login/"] button[type="submit"]').click()
        page.wait_for_url(origin + "/")
        print("Signed in after the restart")

    cookies = {c["name"]: c for c in ctx.cookies(origin)}
    session = cookies["denny_floppy_sessionid"]
    assert session["secure"] and session["httpOnly"] and cookies["csrftoken"]["secure"]
    if phase == "install":
        response = client.post("/list/create", form={"name": title, "format": "json"},
                               headers={"Origin": origin, "X-CSRFToken": cookies["csrftoken"]["value"]})
        assert response.ok and response.json()["success"], response.status
    assert page.goto("/lists").ok
    expect(page.locator("body")).to_contain_text(title)
    print("Verified saved list after", phase)
    browser.close()
