"""Test the browser UI and offline content on a disposable Umbrel host."""
from pathlib import Path
import sys
import time

from playwright.sync_api import expect, sync_playwright


domain, phase, directory = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:53846"
owner = sys.stdin.readline().strip()
fixture = Path(directory) / "previews"
fixture.mkdir(exist_ok=True)
expect.set_options(timeout=30000)


def checked(response):
    assert response.ok, (response.url, response.status)
    return response


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, viewport={"width": 1710, "height": 930})
    api = context.request
    for route in ["/", "/api/health", "/library/", "/learn/", "/exercises/"]:
        res = api.get(route, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], route
    checked(api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}))
    assert checked(api.get("/api/health")).json()["status"] == "ok"
    assert api.post("/api/system/services/install", data={}).status == 403
    print("Verified HTTPS login and protected routes after", phase)

    for _ in range(60):
        services = checked(api.get("/api/system/services")).json()
        states = {s["ui_location"]: s["status"] for s in services}
        if all(states.get(k) == "running" for k in ("/library/", "/learn/", "/chat")):
            break
        time.sleep(2)
    else:
        raise AssertionError(states)
    print("Verified live service discovery", states)

    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    for href in ["/library/", "/learn/", "/chat", "/maps", "/settings/zim/remote-explorer"]:
        expect(page.locator(f'a[href="{href}"]').first).to_be_visible()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    assert not page.locator('a[href="/supply-depot"]').count()
    page.evaluate("document.fonts.ready")
    if phase == "install":
        page.screenshot(path=fixture / "dashboard.png")
    print("Verified dashboard and links")

    catalog = checked(api.get("/library/catalog/v2/entries?count=5")).text()
    assert "wikipedia" in catalog.lower()
    checked(page.goto("/library/", wait_until="domcontentloaded"))
    expect(page.locator("body")).to_contain_text("Wikipedia", ignore_case=True)
    checked(page.goto("/learn/", wait_until="domcontentloaded"))
    assert page.url.startswith(origin + "/learn/")
    expect(page.locator("body")).to_contain_text("Kolibri", ignore_case=True)
    print("Verified the starter Wikipedia archive and Kolibri in Chromium")

    checked(page.goto("/settings/zim/remote-explorer", wait_until="domcontentloaded"))
    expect(page.locator("body")).to_contain_text("Content Explorer")
    if phase == "install":
        page.evaluate("document.fonts.ready")
        page.screenshot(path=fixture / "explorer.png")
        checked(api.patch("/api/system/settings", headers={"Origin": origin},
                          data={"key": "ui.hasVisitedEasySetup", "value": True}))
    value = checked(api.get("/api/system/settings?key=ui.hasVisitedEasySetup")).json()["value"]
    assert str(value).lower() == "true"
    print("Verified content settings after", phase)
    browser.close()
