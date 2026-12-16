"""Exercise the local BTC Map web server through the Umbrel HTTPS gateway."""
import sys
from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
origin = f"https://{domain}:7935"
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server", "--enable-unsafe-swiftshader"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1368, "height": 648})
    api = context.request
    for route in ["/map", "/api/search/places", "/umbrel/widget"]:
        assert api.get(route, max_redirects=0).status == 302, route
    dashboard = f"https://{domain}"
    assert api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read().strip()},
                    headers={"Origin": dashboard}).ok
    html = api.get("/map").text()
    assert "<title>BTC Map</title>" in html and "umami.btcmap.org/script.js" not in html
    assert api.get("/api/search/places").status == 400
    for route in ["/communities/add", "/verify-location?id=3635&answer=yes"]:
        response = api.get(route, max_redirects=0)
        assert response.status == 302 and response.headers["location"] == "https://btcmap.org" + route
    widget = api.get("/umbrel/widget").json()
    assert widget["type"] == "four-stats" and len(widget["items"]) == 4
    assert widget["items"][0]["title"] == "Merchants"
    assert all(item["text"].replace(",", "").isdigit() or item["subtext"] == "Offline"
               for item in widget["items"])
    print("Widget", widget)
    page = context.new_page()
    page.goto("/map#14/46.0045/8.951", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.locator("canvas.maplibregl-canvas").first).to_be_visible(timeout=60000)
    expect(page.get_by_role("button", name="Search places").first).to_be_visible(timeout=60000)
    assert page.evaluate("performance.getEntriesByType('resource').some(r => r.name.startsWith(location.origin + '/_app/immutable/'))")
    print("Verified local map, search and form destinations after", phase)
    browser.close()
