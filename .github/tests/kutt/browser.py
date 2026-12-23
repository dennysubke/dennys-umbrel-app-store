"""Verify the Kutt admin and recipient flows through Umbrel's HTTPS gateway."""
import sys

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28419"
owner, password = (sys.stdin.readline().strip() for _ in range(2))
headers = {"Origin": origin}
target = "https://example.org/workshop/register"
private_target = "https://example.org/workshop/slides"
expect.set_options(timeout=45000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 940})
    guest = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    public = guest.request
    for path in ("/", "/login", "/create-admin", "/admin", "/settings", "/stats", "/api/links",
                 "/api/auth/create-admin", "/api/v2/auth/create-admin", "/api/v2/users/admin"):
        response = public.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert public.post("/api/v2/links", data={"target": target}, headers=headers, max_redirects=0).status == 401
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    errors = []
    page.on("pageerror", lambda error: errors.append(error.name))
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Kutt").click()

    def submit_credentials(label):
        page.locator("#email").fill("owner@example.org")
        page.locator("#password").fill(password)
        page.get_by_role("button", name=label, exact=True).click()

    if phase == "install":
        expect(page).to_have_url(origin + "/create-admin")
        submit_credentials("Create admin account")
        # A first setup can land on either the login page or the dashboard.
        page.locator("#target, #login-signup .login").first.wait_for()
    else:
        expect(page).to_have_url(origin + "/login")
    if not page.locator("#target").is_visible():
        submit_credentials("Log in")
    expect(page.locator("#target")).to_be_visible()
    expect(page.get_by_role("link", name="Admin", exact=True)).to_be_visible()
    print(phase, "Kutt dashboard ready")

    if phase == "install":
        page.locator("#target").fill(target)
        page.locator("#advanced input").check()
        page.locator("#customurl").fill("rsvp")
        page.locator("#shortener-form .submit").click()
        expect(page.locator("#shorturl h1")).to_have_attribute("data-url", origin + "/rsvp")
        key = api.post("/api/auth/apikey", headers=headers, data={}).json()["apikey"]
        created = public.post("/api/v2/links", headers={**headers, "X-API-Key": key},
                              data={"target": private_target, "password": password, "customurl": "slides",
                                    "expire_in": "7 days"})
        assert created.status == 201 and created.json()["password"] and created.json()["expire_in"]
        page.reload()
    links = {item["address"]: item for item in api.get("/api/links").json()["data"]}
    assert set(links) == {"rsvp", "slides"}
    assert links["rsvp"]["link"] == origin + "/rsvp"
    expect(page.locator("td.short-link")).to_have_count(2)
    page.locator("#search").fill("rsvp")
    expect(page.locator("td.short-link")).to_have_count(1)
    page.get_by_role("button", name="Clear search").click()
    expect(page.locator("td.short-link")).to_have_count(2)
    page.locator("button.qrcode").first.click()
    expect(page.locator("#link-dialog.open .content-wrapper canvas, #link-dialog.open .content-wrapper img").first).to_be_attached()
    assert not errors, errors
    if phase == "restart":
        assert links["rsvp"]["visit_count"] >= 1
        assert links["slides"]["visit_count"] >= 1
    # Kutt excludes bots, including headless clients, from visit statistics.
    visitor = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
    response = public.get("/rsvp", headers={"User-Agent": visitor}, max_redirects=0)
    assert response.status == 302 and response.headers["location"] == target
    recipient = guest.new_page()
    recipient.goto("/slides")
    expect(recipient.locator("#protected-link-password")).to_be_visible()
    assert private_target not in recipient.content()
    unlock = "/api/links/" + links["slides"]["id"] + "/protected"
    assert public.post(unlock, headers=headers, data={"password": "wrong"}).status == 401
    assert public.post(unlock, headers=headers, data={"password": password}).json()["target"] == private_target
    page.goto("/stats?id=" + links["rsvp"]["id"])
    expect(page.locator("#stats .total-number")).not_to_have_text("0")
    assert not errors, errors
    print(phase, "Verified search, QR code, guest redirect, password protection and visit counts")
    browser.close()
