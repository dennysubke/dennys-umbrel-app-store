"""Install Matomo through Umbrel and record a visit without either login."""
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18522"
owner, admin = sys.stdin.read().splitlines()


def advance(selector):
    with page.expect_navigation(wait_until="domcontentloaded", timeout=120000):
        page.locator(selector).last.click(timeout=90000)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    guest = pw.request.new_context(
        base_url=origin,
        user_agent="Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0",
    )
    for route in ["/", "/index.php?module=Installation", "/index.php?module=API",
                  "/config/config.ini.php", "/plugins/", "/piwik.php", "/js/"]:
        assert guest.get(route, max_redirects=0).status in (302, 303, 307, 308, 401, 403), route
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(90000)
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if phase == "install":
        advance(".next-step a")
        assert "action=systemCheck" in page.url
        advance(".next-step a")
        for field, value in {"host": "db", "username": "matomo", "dbname": "matomo",
                             "schema": "Mariadb", "tables_prefix": "matomo_"}.items():
            assert page.locator(f'#databasesetupform [name="{field}"]').input_value() == value, field
        assert page.locator('#databasesetupform [name="password"]').input_value() == "*" * 10
        advance("#databasesetupform input[type=submit]")
        assert "action=tablesCreation" in page.url
        advance(".next-step a")
        for field, value in {"login": "editor", "password": admin, "password_bis": admin,
                             "email": "editor@example.org"}.items():
            page.fill(f'#generalsetupform [name="{field}"]', value)
        advance("#generalsetupform input[type=submit]")
        page.fill('input[name="siteName"]', "Umbrel test")
        # On focus Matomo replaces the example URL with the protocol.
        site_url = page.locator('input[name="url"]')
        site_url.click()
        site_url.fill("https://example.org")
        assert site_url.input_value() == "https://example.org"
        page.locator('select[name="timezone"]').select_option("Europe/London", force=True)
        advance("#websitesetupform input[type=submit]")
        assert "action=trackingCode" in page.url
        snippet = page.locator(".trackingHelp pre").first.inner_text()
        assert all(value in snippet for value in (f"{domain}:18522/", "matomo.js", "matomo.php"))
        advance(".next-step a")
        advance("#defaultsettingsform input[type=submit]")
        print("Verified the setup wizard with a masked database password and a new site")

    assert context.request.get("/config/config.ini.php", max_redirects=0).status == 403
    script = guest.get("/matomo.js", max_redirects=0)
    assert script.ok and "window.Matomo" in script.text()
    response = guest.get("/matomo.php", params={
        "idsite": "1", "rec": "1", "apiv": "1", "send_image": "0",
        "url": f"https://example.org/umbrel-{phase}", "action_name": f"Umbrel {phase}",
    }, max_redirects=0)
    assert response.status == 204, response.status
    page.fill("#login_form_login", "editor")
    page.fill("#login_form_password", admin)
    advance("#login_form_submit")
    page.wait_for_url("**/*module=CoreHome*", timeout=90000)
    assert urlsplit(page.url).netloc == f"{domain}:18522"
    assert not page.locator("#login_form_login").count()
    print("Verified protected login, HTTPS and the public JavaScript and tracking paths after", phase)
    guest.dispose()
    browser.close()
