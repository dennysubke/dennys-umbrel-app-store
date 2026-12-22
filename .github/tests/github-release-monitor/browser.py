"""Test the Umbrel login boundary and upstream's virtual test repository."""
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28404"
owner = sys.stdin.readline().strip()
expect.set_options(timeout=30000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for path in ["/", "/en/settings", "/en/test", "/api/settings-locale", "/api/auth/setup"]:
        res = client.get(path, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], path
    assert client.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open GitHub Release Monitor").click()
        page.wait_for_url(origin + "/**")
    assert urlsplit(page.url).netloc == domain + ":28404"
    expect(page.get_by_role("heading", name="Monitored Repositories")).to_be_visible()
    assert client.get("/api/settings-locale").json()["locale"] == "en"
    assert any(c["name"] == "grm.locale" and c["secure"] for c in context.cookies(origin))

    if phase == "install":
        page.goto("/en/test")
        page.get_by_test_id("setup-test-repository").click()
        expect(page.locator('[data-testid="test-repository-result"][data-result="success"]')).to_be_visible()
        page.goto("/en")
        page.get_by_role("button", name="Refresh", exact=True).click()
        page.get_by_role("button", name="Mark as seen").first.click()
        expect(page.get_by_role("button", name="Mark as new").first).to_be_visible()
        print("Detected and acknowledged a simulated release behind Umbrel login")
    expect(page.locator('a[href="https://github.com/test/test"]').first).to_be_visible()
    expect(page.locator('a[href$="/releases/tag/v1.0.0-simulated"]').first).to_be_visible()
    page.goto("/en/settings")
    delivery = page.get_by_label("Email delivery mode")
    if phase == "install":
        delivery.click()
        page.get_by_role("option", name="Batched", exact=True).click()
        expect(page.locator('[data-testid="autosave-status"][data-status="success"]')).to_be_visible()
        page.reload()
    expect(delivery).to_contain_text("Batched")
    print("Verified saved delivery mode and release on", phase)
    browser.close()
