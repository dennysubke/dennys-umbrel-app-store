"""Exercise the actual Umbrel login and Immich Kiosk with a temporary library."""
from pathlib import Path
import sys
from playwright.sync_api import expect, sync_playwright

domain, stage, folder = sys.argv[1:]
dashboard = "https://" + domain
url = dashboard + ":22832"
key = (Path(folder) / "key").read_text().strip()
password = sys.stdin.read()

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=url, locale="en-US")
    api = context.request
    for route in ["/", "/image", "/health", "/url-builder"]:
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": password},
                    headers={"Origin": dashboard}).ok
    assert api.get("/config").status == 404
    assert api.post("/asset/like").status == 404
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if stage in ("setup", "cleared"):
        expect(page.get_by_role("heading", name="Connect Immich")).to_be_visible(timeout=20000)
        assert "KIOSK_IMMICH_API_KEY" in page.inner_text("body")
        assert "text/html" in api.get("/image").headers["content-type"]
        print("Only setup is visible without a key at", stage)
    else:
        expect(page.locator("#kiosk-container")).to_be_attached(timeout=20000)
        try:
            page.wait_for_function(
                """() => [...document.querySelectorAll('.frame img')].some(
                    img => img.complete && img.naturalWidth > 0 && img.naturalHeight > 0)""",
                timeout=45000)
        except Exception:
            print("Slide did not render. Body excerpt:", page.inner_text("body").replace(key, "***")[:300])
            raise
        assert key not in page.content()
        print("Rendered a real Immich preview after", stage)
        page.goto("/url-builder", wait_until="domcontentloaded")
        expect(page.locator("#url-builder-form")).to_be_visible(timeout=15000)
        expect(page.locator("#url-builder-duration")).to_have_attribute("placeholder", "15")
        assert "Summer walks" in page.content()
        assert key not in page.content()
        result = api.post("/url-builder/build", form={"duration": "30"})
        assert result.ok and key not in result.text()
        assert url + "?duration=30" in result.text() or url + "/?duration=30" in result.text()
        print("URL builder lists a real album and produces an HTTPS link on the Umbrel port")
    browser.close()
