"""Use the HTTPS gateway, then prove a changed password survives an app restart."""
import json
import os
import secrets
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ["PAYMENTER_TEST_STATE"])
origin = os.environ["PAYMENTER_ORIGIN"]
credentials = json.loads((state / "credentials.json").read_text())
first = sys.argv[1] == "install"
rotated = state / "new-password"
password = credentials["defaultPassword"] if first else rotated.read_text()
expect.set_options(timeout=25000)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(base_url=origin, locale="en-US")
    # Keep the test independent of external avatar and font services.
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
    assert page.request.get("/register").status == 404
    page.goto("/admin")
    expect(page).to_have_url(origin + "/login")
    page.locator("#login input[type=email]").fill(credentials["defaultUsername"])
    page.locator("#login input[type=password]").fill(password)
    page.locator("#login button[type=submit]").click()
    expect(page).to_have_url(origin + "/admin")
    expect(page.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
    expect(page.get_by_text("Revenue", exact=True).first).to_be_visible()
    session = next(c for c in page.context.cookies() if c["name"] == "paymenter_session")
    assert session["secure"] and session["httpOnly"]
    for path, title in [("/admin/invoice", "Invoices"), ("/admin/tickets", "Tickets")]:
        page.goto(path)
        expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()

    if first:
        rotated.write_text(secrets.token_hex(20))
        page.goto("/account/security")
        form = page.locator("form").filter(has=page.locator("input[name=current_password]"))
        form.locator("input[name=current_password]").fill(password)
        form.locator("input[name=password]").fill(rotated.read_text())
        form.locator("input[name=password_confirmation]").fill(rotated.read_text())
        form.locator("button[type=submit]").click()
        expect(form.locator("input[name=current_password]")).to_have_value("")
    browser.close()
    print("Verified HTTPS login, secure session, restricted registration, invoices and tickets", sys.argv[1])
