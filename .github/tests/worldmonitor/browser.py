"""Check the real dashboard and its API behind Umbrel's HTTPS proxy."""
import sys
from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
origin = f"https://{domain}:7937"
dashboard = f"https://{domain}"
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server", "--enable-unsafe-swiftshader"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 800})
    api = context.request
    for route in ["/", "/api/sidecar-health", "/api/bootstrap?tier=fast&public=1"]:
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read().strip()},
                    headers={"Origin": dashboard}).ok
    status = api.get("/api/sidecar-health").json()
    assert status["status"] == "ok" and status["mode"] == "docker"
    assert api.get("/api/local-status").status == 403
    assert api.post("/api/wm-session", data={}, headers={"Origin": origin}).json()["token"].startswith("wms_")
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    expect(page.locator("#mapFullscreenBtn")).to_be_visible(timeout=90000)
    expect(page.locator("#unifiedSettingsBtn")).to_be_visible()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    # Public providers occasionally throttle CI traffic. Check the API contract
    # independently of the number of earthquakes the external feed reports.
    for attempt in range(12):
        data = api.get("/api/bootstrap?tier=fast&public=1").json()
        assert "data" in data and "missing" in data
        if data["data"].get("earthquakes"):
            print("Public earthquake records", len(data["data"]["earthquakes"]["earthquakes"]))
            break
        page.wait_for_timeout(2500)
    else:
        print("No earthquake data in the first 30 seconds")
    digest = api.get("/api/news/v1/list-feed-digest?variant=full&lang=en&public=1", timeout=60000).json()
    assert "categories" in digest
    print("Public news categories", len(digest["categories"]))
    print("Verified HTTPS login and dashboard after", phase)
    browser.close()
