"""Create and reopen a disposable encrypted note through the Umbrel HTTPS gateway."""
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

domain, phase = sys.argv[1:]
origin = f"https://{domain}:18481"
owner, admin, password = sys.stdin.read().split()
title = "Travel checklist"
note = "Pack the camera and spare batteries."

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    assert client.get("/admin/", max_redirects=0).status == 302
    assert client.get("/appsettings.json").json()["PublicRegistrationEnabled"] == "false"
    assert client.get(f"http://{domain}:18481/api", max_redirects=0).status in (301, 302, 307, 308)
    assert client.post(f"https://{domain}/trpc/user.login", data={"password": owner},
                       headers={"Origin": f"https://{domain}"}).ok
    page = context.new_page()
    page.goto("/admin/")
    page.fill("#username", "admin")
    page.fill("#password", admin)
    page.locator("button[type=submit]").click()
    page.locator("#password").wait_for(state="hidden")
    page.goto("/admin/users/invites")
    page.wait_for_selector("#maxUses")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    print(f"Verified the admin password and HTTPS on {phase}")

    # This profile has neither the Umbrel session nor an admin cookie.
    vault = browser.new_context(base_url=origin, locale="en-US").new_page()
    vault.set_default_timeout(45000)

    def button(label):
        return vault.get_by_role("button", name=label, exact=True)

    if phase == "install":
        # Wait for the interactive Blazor connection before clicking the invite button.
        page.wait_for_function("() => !!window.Blazor")
        page.wait_for_timeout(1500)
        page.get_by_role("button", name="Create invite", exact=True).click()
        link = page.locator("input[readonly]").input_value()
        assert link.startswith(origin + "/user/setup?invite=")
        vault.goto(link)
        vault.fill("#username", "robin")
        button("Continue").click()
        vault.fill("#password", password)
        vault.fill("#confirmPassword", password)
        button("Create Account").click()
        button("+ New").click()
        button("Note").click()
        vault.fill("#serviceName", title)
        button("Continue").first.click()
        vault.fill("#notes", note)
        button("Save Item").click()
        vault.get_by_text("Edit Item", exact=True).first.wait_for()
        print("Created a vault from a single-use invitation and saved a secure note")
    else:
        vault.goto("/user/login")
        vault.fill("#email", "robin")
        vault.fill("#password", password)
        vault.click("#login-button")
        vault.locator('a[href="/items"]:visible').first.click()
        vault.get_by_text(title, exact=True).first.click()
    vault.get_by_text(note, exact=True).first.wait_for()
    assert urlsplit(vault.url).scheme == "https"
    print(f"Decrypted note verified on {phase}")
    browser.close()
