"""Test the live HTTPS routes behind the Umbrel login, using one local measurement."""
import sys
from playwright.sync_api import sync_playwright, expect

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = base + ":18648"
owner = sys.stdin.readline().strip()
assert owner
expect.set_options(timeout=30000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    api = context.request
    for path in ("/", "/api/status", "/api/results", "/export.csv", "/export.json"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Blip", exact=True).click()
    page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.locator("#measured")).to_be_visible()
    assert api.post("/api/start/Quick").status == 403
    assert api.post("/api/start/invalid", headers={"X-Blip": "1"}).status == 400
    assert api.get("/server.py").status == 404
    assert api.get("/cache/blip").status == 404
    results = api.get("/api/results").json()
    assert len(results) == 1 and results[0]["mode"] == "Quick"
    assert results == api.get("/export.json").json()
    assert "download_mbps" in api.get("/export.csv").text()
    if phase == "install":
        page.locator("#run").click()
        expect(page.locator("#run")).to_have_text("Stop test")
        page.locator("#run").click()
        expect(page.locator("#run")).to_have_text("Start test")
        expect(page.locator("#notice")).to_contain_text("stopped")
    page.get_by_role("link", name="History", exact=True).click()
    page.locator("#table a").first.click()
    expect(page.locator("#quality")).to_be_visible()
    page.set_viewport_size({"width": 360, "height": 780})
    for name in ("Overview", "Quality", "History"):
        page.get_by_role("link", name=name, exact=True).click()
        expect(page.locator("#" + name.lower())).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if phase == "restart":
        page.locator("#table a").first.click()
        page.locator("#delete").click()
        page.locator("#remove").click()
        expect(page.locator("#count")).to_contain_text("0 tests")
        assert api.get("/api/results").json() == []
    print(f"{phase} - authenticated HTTPS dashboard, history, exports and mobile views verified")
    browser.close()
