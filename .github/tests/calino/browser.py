"""Check Umbrel login, a browser-local appointment and an iCalendar export."""

import json
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28426"
owner = sys.stdin.readline().strip()
profile = Path(fixture) / "calendar.json"
title = "Studio breakfast"
place = "Garden Room"
expect.set_options(timeout=30000)


def enter(page, api):
    for path in ("/", "/today", "/calino-version.json", "/calino.config.json"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Calino", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    assert api.get("/calino-version.json").json()["version"] == "0.45.0"
    assert api.get("/calino.config.json").status == 404
    assert api.get("/assets/missing.js").status == 404


def calendar(page):
    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    if phase == "install":
        click("Skip for now")
        click("Got it")
        expect(page.locator('[data-component="header"]')).to_be_visible()
        page.keyboard.press("c")
        page.get_by_placeholder("Event title", exact=True).fill(title)
        page.get_by_placeholder("Add a location", exact=True).fill(place)
        click("Create")
        # Compact month cards can render the title and location in one text node.
        appointment = page.locator("main").get_by_role("button", name=title).first
        expect(appointment).to_be_visible()
        page.reload()
        expect(appointment).to_be_visible()
    page.goto("/today")
    today = page.locator('[data-component="today-view"]')
    expect(today).to_contain_text(title)
    expect(today).to_contain_text(place)
    click("Settings")
    click("Data")
    with page.expect_download() as result:
        click("Export .ics")
    payload = result.value.path().read_text()
    assert "BEGIN:VCALENDAR" in payload and "BEGIN:VEVENT" in payload
    assert f"SUMMARY:{title}" in payload and f"LOCATION:{place}" in payload
    print(phase, "verified Today and an iCalendar download")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(
        base_url=origin, locale="en-US", timezone_id="Europe/Berlin",
        viewport={"width": 1380, "height": 800},
        storage_state=profile if phase == "restart" else None,
    )
    # The local calendar must work even when external fonts and update checks are unavailable.
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    enter(page, context.request)
    calendar(page)
    if phase == "install":
        # Carry over just the app's local state. Always authenticate afresh.
        state = context.storage_state(indexed_db=True)
        app = next(item for item in state["origins"] if item["origin"] == origin)
        assert any(db["name"] == "calino-cache" for db in app["indexedDB"])
        profile.write_text(json.dumps({"cookies": [], "origins": [app]}))
    browser.close()
