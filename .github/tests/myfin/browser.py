"""Use an empty CI instance and fictitious records only."""
import re
import sys
import time
from decimal import Decimal
from playwright.sync_api import sync_playwright, expect

domain, phase = sys.argv[1:]
owner, password = sys.stdin.read().splitlines()
dashboard = f"https://{domain}"
origin = f"{dashboard}:18900"
username = "Rowan"
email = "rowan@example.com"


def button(name):
    return page.get_by_role("button", name=re.compile(f"^{name}$", re.I))


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-GB", viewport={"width": 1260, "height": 940})
    api = context.request
    for route in ["/", "/api/", "/api/accounts", "/api/user/backup"]:
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": owner},
                    headers={"Origin": dashboard}).ok
    assert api.get("/api/").json()["version"] == "5.10.0"
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if phase == "install":
        page.wait_for_url("**/#/setup")
        expect(page.locator("#currency")).to_have_value(re.compile("EUR"))
        button("Next").click()
        for field, value in [("username", username), ("email", email), ("email2", email)]:
            page.locator("#" + field).fill(value)
        button("Next").click()
        for field in ("password", "password2"):
            page.locator("#" + field).fill(password)
        button("Next").click()
        button("Sign In").click()
        print("First user created in the setup wizard")
    page.wait_for_url("**/#/auth")
    assert api.get("/api/accounts").status == 401
    other = {"username": "River", "password": password, "email": "river@example.com"}
    assert api.post("/api/users", data=other).status == 401
    assert api.post("/api/setup/init", data=dict(other, currency="EUR")).status == 406
    page.locator("#username").fill(username)
    page.locator("#password").fill(password)
    with page.expect_response(origin + "/api/auth*") as login:
        page.locator("button[type=submit]").click()
    page.wait_for_url("**/#/dashboard")
    session = login.value.json()
    headers = {"sessionkey": session["sessionkey"], "authusername": username}
    assert session["currency"] == "EUR"
    print("Umbrel access controls, restricted signup and MyFin login verified")

    def get(path):
        result = api.get("/api/" + path, headers=headers)
        assert result.ok, (path, result.status)
        return result.json()

    def post(path, data):
        result = api.post("/api/" + path, headers=headers, data=data)
        assert result.ok, (path, result.status)

    if phase == "install":
        post("accounts", dict(name="Daily wallet", type="CHEAC", status="Ativa",
                              exclude_from_budgets=False, current_balance=0, color_gradient="lush-gradient"))
        aid = get("accounts")[0]["account_id"]
        now = int(time.time())
        post("trxs/step1", dict(amount=125, type="I", description="Opening deposit",
                                account_to_id=aid, date_timestamp=now-60, is_essential=False))
        post("trxs/step1", dict(amount=18.37, type="E", description="Farmers market",
                                account_from_id=aid, date_timestamp=now, is_essential=True))
    accounts = get("accounts")
    assert len(accounts) == 1 and Decimal(str(accounts[0]["balance"])) == Decimal("106.63")
    backup = get("user/backup")
    assert [a["name"] for a in backup["accounts"]] == ["Daily wallet"]
    assert sorted(int(row["amount"]) for row in backup["transactions"]) == [1837, 12500]
    page.goto("/#/transactions")
    expect(page.get_by_text("Farmers market", exact=True).first).to_be_visible(timeout=30000)
    expect(page.get_by_text("Opening deposit", exact=True).first).to_be_visible(timeout=30000)
    print("Verified both transactions, exact balance and JSON backup on", phase)
    browser.close()
