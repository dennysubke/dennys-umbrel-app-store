"""Test the actual TapMap UI through a new Umbrel session on both visits."""
import re
import sys
from playwright.sync_api import expect, sync_playwright

domain, port, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28387"
owner = sys.stdin.readline().strip()
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin)
    api = context.request
    for path in ("/", "/_dash-layout"):
        response = api.get(path, max_redirects=0, timeout=10000)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"]
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/")
    expect(page.locator(".app-title")).to_have_text("TapMap", timeout=30000)
    print("Umbrel login and Dash UI passed")
    expect(page.locator("#map path.choroplethlocation").first).to_be_attached(timeout=60000)
    expect(page.locator("#status_bar")).to_contain_text("STATUS: OK", timeout=240000)
    expect(page.locator("#status_bar")).to_contain_text("DB-IP", timeout=15000)
    expect(page.locator("#modal_overlay")).not_to_have_class(re.compile("is-open"), timeout=15000)
    print("World map, connection polling and DB-IP passed")

    def close_dialog():
        # Dash finishes the server callback after the close click returns.
        page.locator("#btn_close").click()
        expect(page.locator("#modal_overlay")).not_to_have_class(re.compile("is-open"))
        expect(page.locator("#modal_body")).to_be_empty()

    page.keyboard.press("o")
    page.locator("#toggle_open_ports_system input").check()
    expect(page.locator("#modal_body td").filter(has_text=re.compile("^" + port + "$")).first).to_be_visible(timeout=15000)
    close_dialog()
    page.keyboard.press("d")
    expect(page.locator("#modal_body h1")).to_have_text("Daily Activity Report", timeout=15000)
    close_dialog()
    print("Host listener and daily report passed")

    page.locator("#btn_menu").click()
    toggle = page.locator("#menu_notifications")
    if phase == "install":
        expect(toggle).to_have_class(re.compile("is-checked"))
        toggle.click()
    expect(toggle).not_to_have_class(re.compile("is-checked"))
    browser.close()
    print("Notification setting verified after", phase)
