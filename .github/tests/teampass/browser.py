"""Install through Umbrel, then sign in as an independent TeamPass user."""
import os
import sys

from playwright.sync_api import expect, sync_playwright

origin = os.environ["TEAMPASS_ORIGIN"]
dashboard = os.environ["TEAMPASS_DASHBOARD"]
password = "DisposableOnly7-BlueRiver"
install = sys.argv[1] == "install"

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    client = context.request
    page = context.new_page()
    page.set_default_timeout(45000)
    if install:
        for path in ("/install/install.php", "/install/install-steps/run.step3.php", "/install/permissions.php"):
            assert client.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403), path
        assert client.post(dashboard + "/trpc/user.login",
                           data={"password": "disposable-teampass-host"},
                           headers={"Origin": dashboard}).ok
        page.goto("/")
        expect(page.locator("#button_next")).to_be_visible(timeout=45000)
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        page.locator("#button_next").click()
        for step in range(1, 7):
            print("Checking installation step", step, flush=True)
            start = page.locator(f'#button_start[data-step="{step}"]')
            expect(start).to_be_visible(timeout=30000)
            if step == 1:
                expect(page.locator("#absolute_path")).to_have_value("/var/www/html/public")
                expect(page.locator("#url_path")).to_have_value(origin)
            if step == 3:
                expect(page.locator("#db_pw")).to_have_value("managed-by-umbrel")
                expect(page.locator("#db_host")).not_to_be_editable()
            if step == 4:
                page.locator("#admin_name").fill("Robin")
                page.locator("#admin_lastname").fill("Stone")
                page.locator("#admin_email").fill("robin@example.org")
                page.locator("#admin_pwd").fill(password)
                page.locator("#admin_pwd_confirm").fill(password)
            start.click()
            expect(page.locator("#button_next")).to_be_enabled(timeout=120000)
            page.locator("#button_next").click()
        # The official image uses nginx-owned code and linked config. Only
        # acknowledge that specific container layout in this disposable test.
        expect(page.locator("#setup-permissions-refresh")).to_be_enabled(timeout=45000)
        if not page.locator("#setup-permissions-ack").is_visible():
            print(page.locator("#setup-permissions-status").inner_text())
            print(page.locator("#setup-permissions-findings-text").text_content())
        expect(page.locator("#setup-permissions-ack")).to_be_visible(timeout=15000)
        expect(page.locator("#setup-permissions-identity")).to_contain_text("nginx")
        page.locator("#setup-permissions-ack").check()
        page.locator("#setup-permissions-finalize").click()
        expect(page.locator("#setup-permissions-complete")).to_be_visible(timeout=45000)
        print("Verified protected wizard and container permission review")
    else:
        page.goto("/")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        page.locator("#login").fill("admin")
        page.locator("#pw").fill(password)
        page.locator("#but_identify_user").click()
        page.wait_for_url("**/index.php?page=admin")
        expect(page.locator(".tp-account-name")).to_have_text("Robin Stone", timeout=30000)
        expect(page.locator("body")).to_contain_text("3.2.4.8")
        assert any(c["secure"] and c["httpOnly"] for c in context.cookies())
        print("Verified independent TeamPass login and admin dashboard after restart")

        page.goto("/index.php?page=folders")
        page.locator("#folders-complexity option").nth(2).wait_for(state="attached")
        expect(page.locator("#folders-load-progress")).to_be_hidden()
        page.locator('[data-action="new"]').click()
        expect(page.locator("#new-parent")).to_have_value("0")
        page.locator("#new-title").fill("Engineering")
        page.locator("#new-complexity").select_option(index=2, force=True)
        page.locator('[data-action="new-submit"]').click()
        expect(page.locator("#folders-list")).to_contain_text("Engineering", timeout=15000)
        page.reload()
        expect(page.locator("#folders-list")).to_contain_text("Engineering", timeout=15000)
        print("Created and reopened a shared folder")
    browser.close()
