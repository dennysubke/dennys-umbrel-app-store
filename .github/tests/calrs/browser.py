"""Use independent host and guest sessions on a disposable Umbrel installation."""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import secrets
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


EMAIL = "alex@example.test"
TITLE = "Design review"
PROFILE = "/u/alex"
MEETING = PROFILE + "/review"


def submit(page, selector, **fields):
    # Exercise the shipped forms, including their hidden fields and event listeners.
    with page.expect_navigation(wait_until="domcontentloaded"):
        page.locator(selector).evaluate("""
            (form, fields) => {
                for (const [key, value] of Object.entries(fields)) {
                    const el = form.elements.namedItem(key)
                    if (!el) throw Error('Missing field ' + key)
                    el.value = value
                }
                if (!form.checkValidity()) throw Error('Invalid form')
                form.requestSubmit()
            }
        """, fields)


def configure(page, password):
    page.goto("/auth/register")
    submit(page, 'form[action="/auth/register"]', name="Alex Morgan", email=EMAIL, password=password)
    page.goto("/dashboard/admin")
    assert urlparse(page.url).path == "/dashboard/admin"
    print("First user has admin access")
    page.goto("/dashboard/settings")
    submit(page, "form:not([action])", name="Alex Morgan", username="alex", timezone="UTC")
    page.goto("/dashboard/event-types/new")
    hours = ";".join(f"{day}:09:00-17:00" for day in range(7))
    submit(page, "form:not([action])", title=TITLE, slug="review", duration_min="30",
           location_value="https://example.test/room", min_notice_min="0",
           timezone="UTC", avail_schedule=hours)
    expect(page).to_have_url(re.compile(r"/dashboard/event-types(\?.*)?$"))
    expect(page.locator("body")).to_contain_text(TITLE)
    print("Public event type created")


def slots(page, date):
    page.goto(f"{MEETING}?month={date[:7]}&tz=UTC")
    page.locator(f'.cal-cell[data-date="{date}"]').click()
    picks = page.locator("#slot-list a.slot-pill")
    expect(picks.first).to_be_visible()
    return picks


def calendar(ctx, path):
    assert re.fullmatch(r"/booking/ics/[A-Za-z0-9_-]+", path)
    result = ctx.request.get(path, max_redirects=0)
    assert result.ok and "text/calendar" in result.headers["content-type"]
    assert "BEGIN:VEVENT" in result.text() and TITLE in result.text()


def book(guest, folder):
    page = guest.new_page()
    page.goto(PROFILE)
    expect(page.locator("body")).to_contain_text(TITLE)
    date = (datetime.now(timezone.utc) + timedelta(days=3)).date().isoformat()
    picks = slots(page, date)
    choice = picks.first.get_attribute("href")
    picks.first.click()
    submit(page, 'form[action*="/book"]', name="Jamie Lee", email="jamie@example.test")
    receipt = page.locator('a[href^="/booking/ics/"]')
    expect(receipt).to_be_visible()
    path = receipt.get_attribute("href")
    calendar(guest, path)
    (folder / "booking.json").write_text(json.dumps([date, choice, path]))
    print("A guest booked an open slot and downloaded the calendar invitation")


def verify(guest, folder):
    date, choice, path = json.loads((folder / "booking.json").read_text())
    calendar(guest, path)
    page = guest.new_page()
    picks = slots(page, date)
    assert choice not in picks.evaluate_all("links => links.map(a => a.getAttribute('href'))")
    print("The invitation still works and the booked slot is unavailable after restart")


def main():
    domain, phase, tmp = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    password = sys.stdin.readline().strip()
    folder = Path(tmp)
    base = "https://" + domain
    origin = base + ":18965"
    expect.set_options(timeout=20000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])

        def session():
            ctx = browser.new_context(base_url=origin, locale="en-US", timezone_id="UTC")
            ctx.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
            ctx.set_default_timeout(30000)
            return ctx

        guest = session()
        for path in ("/", "/auth/login", "/auth/register", "/dashboard", "/dashboard/admin",
                     "/dashboard/bookings", "/api/docs", "/api/v1/me", "/mcp", "/oauth/authorize"):
            result = guest.request.get(path, max_redirects=0)
            assert result.status in (301, 302, 303, 307, 308) and "/app-auth" in result.headers["location"], path
        assert guest.request.get("/fonts/inter-latin.woff2", max_redirects=0).ok
        print("Verified Umbrel restrictions and guest access to the booking page resources")
        ctx = session()
        assert ctx.request.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(password)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        key = folder / "owner-password"
        if phase == "create":
            key.write_text(secrets.token_hex(18))
            configure(page, key.read_text())
            book(guest, folder)
        else:
            page.goto("/auth/login")
            submit(page, 'form[action="/auth/login"]', email=EMAIL, password=key.read_text())
            verify(guest, folder)
        page.goto("/dashboard/bookings")
        expect(page.locator("body")).to_contain_text("Jamie Lee")
        expect(page.locator("body")).to_contain_text(TITLE)
        browser.close()


if __name__ == "__main__":
    main()
