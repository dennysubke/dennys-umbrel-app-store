"""Use a fresh browser and a disposable CalDAV account on the test host."""
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28413"
owner, password, cal_password = [sys.stdin.readline().strip() for _ in range(3)]
first = phase == "install"
email = "alex.morgan@example.com"
expect.set_options(timeout=35000)


def connected(page):
    page.locator("[data-phx-main].phx-connected").first.wait_for(timeout=35000)


def capture(page, name):
    if not first:
        return
    page.evaluate("document.fonts.ready")
    page.mouse.move(1, 1)
    page.wait_for_timeout(800)
    page.screenshot(path=Path(os.environ["SCREEN_DIR"]) / (name + ".png"), animations="disabled")


def onboarding(page):
    next_step = page.locator('button[phx-click="next_step"]:visible').first
    expect(page.locator("#onboarding-step-heading-profile")).to_be_visible()
    connected(page)
    page.locator("#full_name").fill("Alex Morgan")
    page.locator("#full_name").blur()
    expect(page.locator("#username")).not_to_have_value("")
    page.wait_for_timeout(700)
    next_step.click()
    expect(page.locator("#onboarding-step-heading-connect_calendar")).to_be_visible()
    capture(page, "providers")
    page.locator('[phx-value-option="caldav"]').click()
    page.locator("#caldav_url").fill("http://calendar:5232")
    page.locator("#caldav_username").fill("alex")
    page.locator("#caldav_password").fill(cal_password)
    page.locator('#caldav-form button[type="submit"]').click()
    expect(next_step).to_be_enabled(timeout=60000)
    print("Connected a writable CalDAV calendar")
    next_step.click()
    expect(page.locator("#onboarding-step-heading-meeting")).to_be_visible()
    page.locator("#meeting-name").fill("Consultation")
    page.locator("#meeting-name").blur()
    page.locator("#meeting-duration-45").click()
    expect(page.locator("#meeting-duration-45")).to_have_attribute("aria-pressed", "true")
    capture(page, "meeting")
    next_step.click()
    expect(page.locator("#onboarding-step-heading-choose_theme")).to_be_visible()
    capture(page, "themes")
    next_step.click()
    keep = page.locator("#onboarding-keep-copy")
    expect(keep).to_be_enabled()
    address = keep.get_attribute("data-copy-text")
    assert address.startswith(origin + "/"), "Incorrect generated booking origin"
    keep.click()
    page.locator("#onboarding-finish:not([aria-disabled])").click()
    return address


def verify(page):
    api = page.context.request
    assert api.get("/healthcheck").json()["status"] in ("ok", "degraded")
    page.goto("/auth/signup" if first else "/auth/login", wait_until="domcontentloaded")
    connected(page)
    if first:
        # Exercise the first administrator flow, with delivery off and no external mailbox.
        shown = time.monotonic()
        form = page.locator("#signup-form")
        form.locator('input[type="email"]').fill(email)
        form.locator("#password-input").fill(password)
        terms = form.locator('input[type="checkbox"]')
        if terms.count():
            terms.first.check()
        time.sleep(max(0, 2.5 - (time.monotonic() - shown)))
        form.locator('button[type="submit"]').click()
        expect(page.locator("#login-form")).to_be_visible()
        print("Created the first account with delivery disabled")
    form = page.locator("#login-form")
    form.locator('input[name="email"]').fill(email)
    form.locator("#password-input").fill(password)
    form.locator('button[type="submit"]').click()
    address = onboarding(page) if first else None
    expect(page.locator("#dashboard-root")).to_be_visible(timeout=50000)
    connected(page)
    page.goto("/admin", wait_until="domcontentloaded")
    connected(page)
    assert urlparse(page.url).path.startswith("/admin")
    page.goto("/dashboard/meeting-settings", wait_until="domcontentloaded")
    connected(page)
    expect(page.get_by_text("Consultation", exact=True).first).to_be_visible()
    print("Verified administrator access and saved meeting type on", phase)
    if first:
        capture(page, "types")
        for view in ("availability", "pages", "calendar-integration", "calendar"):
            page.goto("/dashboard/" + view, wait_until="domcontentloaded")
            connected(page)
            capture(page, view)
        page.goto(address, wait_until="domcontentloaded")
        connected(page)
        expect(page.get_by_text("Consultation", exact=True).first).to_be_visible()
        capture(page, "booking")


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=False, args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block",
                                  viewport={"width": 1440, "height": 856}, device_scale_factor=1.5,
                                  permissions=["clipboard-read", "clipboard-write"])
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    for path in ("/", "/auth/signup", "/admin", "/healthcheck"):
        response = context.request.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Tymeslot").click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    try:
        verify(page)
    except Exception:
        print("Last screen:", urlparse(page.url).path)
        print("Visible headings:", page.locator("h1:visible, h2:visible").all_text_contents()[:6])
        print("Messages:", page.locator('[role="alert"]:visible, #calendar-form-error:visible').all_text_contents()[:4])
        raise
    finally:
        browser.close()
