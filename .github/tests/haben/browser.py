"""Check the real HTTPS setup and sign in with the saved account after a restart."""
import sys
from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
password, code, secret = sys.stdin.read().splitlines()
origin = f"https://{domain}:7936"
dashboard = f"https://{domain}"
email = "owner@example.org"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="de-DE")
    api = context.request
    for route in ["/", "/setup", "/api/health"]:
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": password},
                    headers={"Origin": dashboard}).ok
    assert api.get("/api/health").json()["status"] == "pass"
    page = context.new_page()
    page.goto("/")
    page.locator('html[data-bereit="1"]').wait_for()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if phase == "install":
        page.wait_for_url("**/setup")
        # The setup code must be the one shown to the Umbrel owner.
        page.locator('input[name="setupCode"]').fill(code)
        page.locator('input[name="name"]').fill("Test Owner")
        page.locator('input[name="email"]').fill(email)
        page.locator('input[name="password"]').fill(secret)
        page.get_by_role("button", name="Konto anlegen").click()
        page.get_by_role("link", name="Später").click()
        page.get_by_role("group", name="Wie bist du selbständig?").wait_for()
        page.get_by_role("link", name="Später").click()
    else:
        page.get_by_role("button", name="Passwort verwenden").click()
        page.locator('input[name="email"]').fill(email)
        page.locator('input[name="password"]').fill(secret)
        page.get_by_role("button", name="Mit Passwort anmelden").click()
    page.wait_for_url(origin + "/")
    page.goto("/einstellungen")
    expect(page.get_by_role("form", name="Firmendaten")).to_be_visible(timeout=30000)
    assert api.get("/api/auth/get-session").json()["user"]["email"] == email
    print("Verified HTTPS login and settings after", phase)
    browser.close()
