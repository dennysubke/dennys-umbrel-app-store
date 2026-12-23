"""Test a disposable TimeTracker install with synthetic data over Umbrel HTTPS."""

import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28424"
owner, initial, changed = [sys.stdin.readline().strip() for _ in range(3)]
project = "Coastal trail guide"
expect.set_options(timeout=35000)


def enter(page, api):
    for path in ("/", "/login", "/setup", "/timer/status", "/api/v1/info"):
        res = api.get(path, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open TimeTracker", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin


def setup(page):
    page.wait_for_url("**/setup")
    for step in range(1, 7):
        if step == 2:
            page.locator('[name="module_preset"][value="everything"]').check()
        if step == 3:
            page.locator("#timezone").select_option("Europe/Berlin")
        if step == 4:
            page.locator("#company_name").fill("Northline Studio")
        if step == 5:
            expect(page.locator("#allow_self_register")).not_to_be_checked()
        page.locator("#setup-next-btn").click()
    page.locator("#telemetry_enabled").uncheck()
    page.locator("#setup-submit-btn").click()


def login(page, password):
    page.wait_for_url("**/login**")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(password)
    page.locator('form[action*="login"] button[type=submit]').click()


def verify(page, api):
    if phase == "install":
        setup(page)
        login(page, initial)
        page.wait_for_url("**/change-password")
        page.locator("#current_password").fill(initial)
        page.locator("#new_password").fill(changed)
        page.locator("#confirm_password").fill(changed)
        page.locator("form:has(#current_password) button[type=submit]").click()
    else:
        login(page, changed)
    page.wait_for_url("**/dashboard")
    expect(page.locator('meta[name="csrf-token"]')).to_have_count(1)
    assert any(c["name"] == "__Host-timetracker_session" and c["secure"] and c["httpOnly"]
               for c in page.context.cookies())
    print(phase, "verified TimeTracker login and secure session")
    headers = {
        "X-Requested-With": "XMLHttpRequest", "Accept": "application/json",
        "X-CSRFToken": page.locator('meta[name="csrf-token"]').get_attribute("content"),
        "Referer": page.url, "Origin": origin,
    }

    def submit(path, **form):
        response = api.post(path, headers=headers, form=form)
        assert response.ok, (path, response.status)
        return response

    if phase == "install":
        client = submit("/clients/create", name="Harbor Press", billable="on").json()
        item = submit("/projects/create", name=project, client_id=str(client["id"]),
                      hourly_rate="85", budget_amount="4800", billable="on").json()
        submit("/timer/start", project_id=str(item["id"]), notes="Illustrate the trail map")
    state = api.get("/timer/status").json()
    assert state["active"] and state["timer"]["project_name"] == project
    print(phase, "verified running project timer")
    if phase == "restart":
        submit("/timer/stop")
        assert not api.get("/timer/status").json()["active"]
        page.goto("/time-entries", wait_until="domcontentloaded")
        expect(page.locator("body")).to_contain_text(project)
        for path in ("/projects", "/reports", "/invoices"):
            r = api.get(path, max_redirects=0)
            assert r.status == 200, (path, r.status)
        print("Verified saved hours, projects, reports and invoicing pages")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", timezone_id="Europe/Berlin")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    enter(page, context.request)
    verify(page, context.request)
    browser.close()
