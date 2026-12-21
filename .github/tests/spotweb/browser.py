"""Check the HTTPS gateway, owner login and a private, empty NNTP test group."""
import sys

from playwright.sync_api import expect, sync_playwright

domain, stage = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18955"
password, owner_password = sys.stdin.read().splitlines()
expect.set_options(timeout=20000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/api?t=caps", "/retrieve.php", "/?page=editsettings"]:
        response = client.get(route, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], route
    assert client.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
    for route in ["/install.php", "/dbsettings.inc.php", "/cache/.gitkeep"]:
        assert client.get(route).status == 403, route
    page = context.new_page()
    page.goto("/")
    page.locator("#loginUsername").fill("umbrel")
    page.locator("#loginPassword").fill(owner_password)
    page.locator("#dologin").click()
    expect(page.locator(".toolbarButton.config")).to_be_visible()
    page.goto("/?page=editsettings")
    page.locator('a[href="#editsettingstab-2"]').click()
    server = page.locator('[name="editsettingsform[nntp_nzb][host]"]')
    port = page.locator('[name="editsettingsform[nntp_nzb][port]"]')
    tls = page.locator("#use_encryption_nzb")
    if stage == "install":
        expect(server).to_have_value("")
        expect(port).to_have_value("563")
        expect(tls).to_be_checked()
        expect(page.locator("#use_verifyname_nzb")).to_be_checked()
        # The disposable server is bound to the web container's loopback.
        server.fill("127.0.0.1")
        tls.uncheck()
        port.fill("21119")
        page.get_by_role("button", name="Test connection").first.click()
        expect(page.locator(".serverTestResult.ok").first).to_be_visible()
        # Keep the test independent of public moderation feeds.
        for key in ["external_blacklist", "external_whitelist"]:
            page.locator(f'[name="editsettingsform[{key}]"]').evaluate("box => box.checked = false")
        page.locator('[name="editsettingsform[submitedit]"]').click()
        page.wait_for_url("**saved=1*")
        page.goto("/?page=editsettings")
        page.locator('a[href="#editsettingstab-2"]').click()
    expect(server).to_have_value("127.0.0.1")
    expect(port).to_have_value("21119")
    expect(tls).not_to_be_checked()
    print("Verified Spotweb login and provider settings", stage)
    browser.close()
