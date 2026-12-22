"""Exercise the administrator setup, a family purchase and a saved Secret Santa draw."""
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28406"
owner, admin, member = [sys.stdin.readline().strip() for _ in range(3)]
expect.set_options(timeout=20000)


def login(page, name, password):
    page.locator("#username").fill(name)
    page.locator("#password").fill(password)
    page.locator('#regular-login [type="submit"]').click()
    expect(page).to_have_url(origin + "/dashboard")
    expect(page.locator("main")).to_contain_text("Alex Green")


def open_app(browser):
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    # Keep test accounts and browser traffic local. No CDN is needed for this flow.
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    if phase == "install":
        for path in ("/", "/setupadmin", "/login", "/dashboard", "/secret_santa"):
            result = context.request.get(path, max_redirects=0)
            assert result.status in (301, 302, 303, 307, 308) and "/app-auth" in result.headers["location"], path
        assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                    headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if phase == "install" and "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open GiftManager").click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    return page


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    page = open_app(browser)
    api = page.context.request
    if phase == "install":
        expect(page).to_have_url(origin + "/setupadmin")
        page.locator("#admin_username").fill("alex")
        page.locator("#admin_password").fill(admin)
        page.locator("#full_name").fill("Alex Green")
        page.locator("#birthday").fill("1990-04-04")
        page.get_by_role("button", name="Create Admin Account").click()
    expect(page).to_have_url(origin + "/login")
    assert api.get("/setupadmin", max_redirects=0).headers["location"].endswith("/login")
    login(page, "alex", admin)
    if phase == "install":
        for username, name in (("chris", "Chris Lake"), ("robin", "Robin Hill")):
            result = api.post("/add_user", form={"username": username, "password": member,
                              "full_name": name, "birthday": "1994-05-01", "avatar": "avatar2.png"})
            assert result.ok and name in result.text()
        page.goto("/add_idea/alex")
        page.locator("#name").fill("Pocket sketchbook")
        page.locator("#description").fill("Plain pages")
        page.locator("#value").fill("12")
        page.get_by_role("button", name="Submit", exact=True).click()
        expect(page.locator("#ideasList")).to_contain_text("Pocket sketchbook")
        page.goto("/secret_santa")
        page.locator("#poolName").fill("Winter")
        for username in ("alex", "chris", "robin"):
            page.locator("#p_" + username).check()
        page.locator("#instructions").fill("Bring one wrapped gift.")
        page.get_by_role("button", name="Create Pool", exact=True).click()
        expect(page.locator(".download-banner")).to_contain_text("Winter")
    page.goto("/secret_santa_assignments")
    expect(page.locator("body")).to_contain_text("Bring one wrapped gift.")
    page.goto("/my_ideas")
    expect(page.locator("#ideasList")).to_contain_text("Plain pages")
    expect(page.locator("#ideasList")).not_to_contain_text("Purchased by")
    page.goto("/logout")
    login(page, "chris", member)
    page.goto("/user_gift_ideas/alex")
    if phase == "install":
        buy = page.locator(".mark-as-bought-button")
        idea = buy.get_attribute("data-idea-id")
        buy.click()
        expect(page.locator("main")).to_contain_text("Me (chris)")
        page.goto("/logout")
        login(page, "robin", member)
        result = api.post("/mark_as_bought/" + idea, data={"anonymous": False})
        assert result.status == 409 and result.json()["status"] == "already_bought"
        page.goto("/user_gift_ideas/alex")
        expect(page.locator("main")).to_contain_text("Purchased by: Chris Lake")
    else:
        expect(page.locator("main")).to_contain_text("Me (chris)")
        page.goto("/bought_items")
        expect(page.locator("main")).to_contain_text("Pocket sketchbook")
    print("Verified accounts, wish list, purchase and Secret Santa on", phase)
    browser.close()
