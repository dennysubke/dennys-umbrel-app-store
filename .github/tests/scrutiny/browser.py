"""Check the real HTTPS gateway, UI, SQLite metadata and InfluxDB readings."""
import sys
import time

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
origin = f"https://{domain}:18485"
password = sys.stdin.readline().strip()

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ("/web/", "/api/summary", "/api/health"):
        assert client.get(route, max_redirects=0).status == 302, route
    dashboard = f"https://{domain}"
    assert client.post(dashboard + "/trpc/user.login", data={"password": password},
                       headers={"Origin": dashboard}).ok
    assert client.get("/api/health").json()["success"]
    for _ in range(30):
        summary = client.get("/api/summary").json()["data"]["summary"] or {}
        matches = [(key, item) for key, item in summary.items()
                   if item["device"]["serial_number"] == "TEST-ONLY-098" and item.get("smart")]
        if matches:
            break
        time.sleep(2)
    assert len(matches) == 1, "Missing or duplicate test drive"
    key, item = matches[0]
    assert item["smart"]["temp"] == 36
    details = client.get(f"/api/device/{key}/details").json()["data"]
    assert details["smart_results"] and details["device"]["device_protocol"] == "NVMe"
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    expect(page.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible(timeout=30000)
    expect(page.get_by_text("Scrutiny CI NVMe", exact=False).first).to_be_visible(timeout=20000)
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    browser.close()
    print("Verified HTTPS login, dashboard and persisted NVMe metrics after", phase)
