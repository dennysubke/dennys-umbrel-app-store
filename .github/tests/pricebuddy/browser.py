"""Sign in through the real Umbrel HTTPS proxy and open the saved product."""
import re
import sys
from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:53844"
owner, password = sys.stdin.read().splitlines()
expect.set_options(timeout=30000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin)
    for route in ["/", "/admin", "/api/user"]:
        res = context.request.get(route, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], route
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.route("https://fonts.bunny.net/**", lambda route: route.abort())
    assert page.goto("/admin", wait_until="domcontentloaded").ok
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.wait_for_function("() => !!window.Livewire")
    page.locator('input[type=email]').first.fill("admin@example.com")
    page.locator('input[type=password]').first.fill(password)
    page.locator('input[type=password]').first.press("Enter")
    page.wait_for_url(re.compile(r"/admin/?$"), wait_until="domcontentloaded")
    expect(page.locator("body")).to_contain_text("Products")
    assert any(c["name"] == "denny_pricebuddy_session" and c["secure"] and c["httpOnly"]
               for c in context.cookies(origin))
    assert page.goto("/admin/products", wait_until="domcontentloaded").ok
    expect(page.locator("body")).to_contain_text("Umbrel Desk Lamp")
    if phase == "install":
        assert page.goto("/admin/tags/create", wait_until="domcontentloaded").ok
        page.wait_for_function("() => !!window.Livewire")
        page.locator('input[id$=".name"]').first.fill("Office equipment")
        page.get_by_role("button", name="Create", exact=True).first.click()
        page.wait_for_url(re.compile(r"/admin/tags/?$"), wait_until="domcontentloaded")
    else:
        assert page.goto("/admin/tags", wait_until="domcontentloaded").ok
    expect(page.locator("body")).to_contain_text("Office equipment")
    print("Verified HTTPS login, watchlist and custom tag after", phase)
    browser.close()
