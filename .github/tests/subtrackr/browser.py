"""Install and reopen SubTrackr through Umbrel. Only synthetic records and credentials."""
from datetime import date, timedelta
import re
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28392"
owner, password = (sys.stdin.readline().strip() for _ in range(2))
first = phase == "install"
item = "Family Music"
renewal = date.today() + timedelta(days=16)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", timezone_id="UTC")
    api = context.request
    client = pw.request.new_context(base_url=origin)
    for path in ("/", "/settings", "/api/subscriptions", "/api/settings/apikeys",
                 "/api/settings/ical/url", "/api/export/json", "/api/backup"):
        r = client.get(path, max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/healthz").json()["status"] == "healthy"
    for path in ("/api/v1/subscriptions", "/api/v1/stats", "/api/v1/export/json", "/api/v1/export/csv"):
        assert client.get(path, max_redirects=0).status == 401, path
    assert client.get("/ical/disabled", max_redirects=0).status == 404

    page = context.new_page()
    page.set_default_timeout(25000)
    if first:
        assert api.get("/api/settings/auth/status").json()["enabled"] is False
        assert api.get("/api/export/json").json()["subscriptions"] == []
        assert api.post("/api/settings/base-url", form={"base_url": origin}).json()["base_url"] == origin
        assert api.post("/api/settings/currency", form={"currency": "EUR"}).ok
        category = api.post("/api/categories", data={"name": "Music"}).json()["id"]
        page.goto("/subscriptions", wait_until="networkidle")
        page.locator("header button:has-text('Add')").first.click()
        form = page.locator('form[hx-post="/api/subscriptions"]')
        form.locator("#name").fill(item)
        form.locator("#cost").fill("12.50")
        form.locator("#category_id").select_option(str(category))
        form.locator("#schedule_combo").select_option("Monthly_1")
        form.locator("#status").select_option("Active")
        form.locator("#renewal_date").fill(renewal.isoformat())
        with page.expect_response("**/api/subscriptions") as created:
            form.locator('button[type="submit"]').click()
        assert created.value.status == 201
        expect(page.locator("main")).to_contain_text(item)
        print("Created subscription in the web form")

        # Local passwords require saved email settings. No SMTP test or delivery.
        smtp = {"smtp_host": "smtp.example.invalid", "smtp_port": "587", "smtp_username": "test",
                "smtp_password": password, "smtp_from": "from@example.invalid", "smtp_to": "to@example.invalid"}
        assert api.post("/api/settings/smtp", form=smtp).ok
        assert api.post("/api/settings/auth/setup", form={
            "username": "Owner", "password": password, "confirm_password": password}).ok
    assert api.get("/api/export/json", headers={"Accept": "application/json"}).status == 401
    page.goto("/", wait_until="networkidle")
    page.get_by_label("Username").fill("Owner")
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url(origin + "/", wait_until="networkidle")
    session = next(c for c in context.cookies(origin) if c["name"] == "subtrackr_session")
    assert session["secure"] and session["httpOnly"]
    expect(page.locator("main")).to_contain_text(item)
    row, = api.get("/api/export/json").json()["subscriptions"]
    assert row["name"] == item and row["cost"] == 12.5 and row["original_currency"] == "EUR"
    assert row["category"]["name"] == "Music" and row["schedule"] == "Monthly"
    assert item in api.get("/api/export/csv").text()
    assert item in api.get("/api/export/ical").text()
    assert api.get("/api/stats").json()["total_annual_spend"] == 150
    day = date.fromisoformat(row["renewal_date"][:10])
    page.goto(f"/calendar?year={day.year}&month={day.month}")
    expect(page.locator("#calendar-grid")).to_contain_text(item)
    page.goto("/analytics")
    expect(page.locator("main")).to_contain_text("Music")
    print("Login, category, calendar, analytics and three exports passed on", phase)

    # These requests use a separate client without either login cookie.
    link = api.post("/api/settings/ical/toggle").json()["url"]
    assert link.startswith(origin + "/ical/")
    path = urlparse(link).path
    assert client.get("/ical/invalid", max_redirects=0).status == 401
    feed = client.get(path, max_redirects=0)
    assert feed.status == 200 and item in feed.text() and "BEGIN:VCALENDAR" in feed.text()
    assert api.post("/api/settings/ical/regenerate").ok
    assert client.get(path).status == 401
    assert api.post("/api/settings/ical/toggle").json()["enabled"] is False
    assert client.get(path).status == 404

    issued = api.post("/api/settings/apikeys", form={"name": "Temporary client"}).text()
    key = re.search(r"sk_[0-9a-f]{64}", issued).group()
    key_id = re.search(r'hx-delete="/api/settings/apikeys/(\d+)"', issued)[1]
    headers = {"X-API-Key": key}
    assert client.get("/api/v1/stats", headers=headers).json()["active_subscriptions"] == 1
    assert item in client.get(f"/api/v1/subscriptions/{row['id']}", headers=headers).text()
    assert api.delete("/api/settings/apikeys/" + key_id).ok
    assert client.get("/api/v1/stats", headers=headers).status == 401
    assert api.get("/api/auth/logout", max_redirects=0).status in (200, 302, 303)
    assert api.get("/api/backup", headers={"Accept": "application/json"}).status == 401
    print("Calendar secret, API key, revocation and logout passed on", phase)
    client.dispose()
    browser.close()
