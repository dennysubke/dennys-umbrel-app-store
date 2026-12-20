"""Check the real Homer UI through Umbrel's login and local HTTPS gateway."""
import sys

from playwright.sync_api import expect, sync_playwright

domain, stage = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18944"
expect.set_options(timeout=30000)
titles = {
    "initial": "My Umbrel",
    "edited": "Reading room",
    "restart": "Reading room",
    "switched": "Other dashboard",
}

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, color_scheme="light", locale="en-US")
    client = context.request
    for route in ["/", "/assets/config.yml", "/assets/guide.yml"]:
        response = client.get(route, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308, 401, 403), (route, response.status)
    assert client.post(base + "/trpc/user.login", data={"password": sys.stdin.read()},
                       headers={"Origin": base}).ok
    assert client.get("/VERSION").text().strip() == "26.12.2"
    assert client.get("/assets/manifest.json").json()["short_name"] == "Homer"
    assert client.get("/assets/icons/pwa-192x192.png").ok
    config = client.get("/assets/config.yml")
    assert config.ok and titles[stage] in config.text()
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    expect(page.locator("h1")).to_have_text(titles[stage])
    assert page.evaluate("window.isSecureContext && location.origin") == origin

    if stage == "initial":
        for path in ["private.txt", "linked.yml"]:
            status = client.get("/assets/" + path).status
            assert status in (403, 404), (path, status)
        expect(page.locator("a.card-link")).to_have_count(9)
        expect(page.locator("a.card-link[aria-label=Files]")).to_have_attribute("href", base + "/files/Home")
        page.keyboard.press("/")
        search = page.locator("#search")
        expect(search).to_be_focused()
        search.fill("storage")
        expect(page.locator("a.card-link")).to_have_count(1)
        expect(page.locator("a.card-link")).to_have_attribute("aria-label", "Files")
        page.keyboard.press("Escape")
        expect(page.locator("a.card-link")).to_have_count(9)
        page.locator("a[href='#guide']").first.click()
        expect(page.locator("h1")).to_have_text("Dashboard guide")
        expect(page.locator(".message")).to_contain_text("config.yml")
        expect(page.locator("a.card-link")).to_have_count(6)
        theme = page.locator("[aria-label='Toggle dark mode']")
        theme.click()
        theme.click()
        expect(page.locator("#app.dark")).to_be_visible()
        for width in [360, 390, 1280]:
            page.set_viewport_size({"width": width, "height": 850})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    elif stage == "switched":
        assert client.get("/assets/guide.yml").status == 404
    browser.close()
