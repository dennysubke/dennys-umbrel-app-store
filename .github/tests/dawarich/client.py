"""Check both sides of location sync through Umbrel's real HTTPS gateway."""
from pathlib import Path
import os
import sys
import time

from playwright.sync_api import sync_playwright


domain, phase, folder = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:8955"
owner, password = sys.stdin.read().splitlines()
upgrade = os.environ["SCENARIO"] == "upgrade"
record = Path(folder) / "key"
email = "demo@dawarich.app" if upgrade else "traveller@example.org"
if upgrade:
    password = "password"


def check(response, status=200):
    assert response.status == status, (response.url.split("?")[0], response.status)
    return response


def check_key_form(page, token):
    # A native form submission honors Referrer-Policy differently from fetch().
    # Follow the same link as the user, including a retry after a typo.
    # The hidden onboarding dialog also contains this link.
    page.get_by_role("link", name="Show API key and QR code", exact=True).click()
    form = page.locator('form[action="/settings/api_key"]')
    field = form.locator('input[name="current_password"]')
    field.wait_for()
    assert page.locator("main code").count() == 0
    for value, status in [("wrong-password", 422), (password, 200)]:
        field.fill(value)
        with page.expect_response(lambda r: r.request.method == "POST" and r.url == origin + "/settings/api_key") as event:
            form.locator('[type="submit"]').click()
        response = check(event.value, status)
        assert response.request.header_value("origin") == origin
        assert "no-store" in response.headers["cache-control"]
        if status == 422:
            page.locator('main [role="alert"]').wait_for()
            assert page.locator("main code").count() == 0
    assert page.locator("main code").first.inner_text() == token
    page.locator("main svg path").first.wait_for()
    print("Verified password rejection, retry, existing API key and QR code in Chromium")


with sync_playwright() as pw:
    # No Umbrel cookies. This context makes the same requests as a native client.
    client = pw.request.new_context(base_url=origin, max_redirects=0)
    health = check(client.get("/api/v1/health"))
    print("Server version", health.headers.get("x-dawarich-version"))
    assert health.headers.get("x-dawarich-version") == os.environ["EXPECTED_VERSION"]
    assert health.json()["status"] == "ok"
    check(client.get("/api/v1/points"), 401)
    for route in ["/", "/setup/new"]:
        assert client.get(route).status in (302, 303, 307, 308, 401, 403)

    if phase == "initial":
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        context = browser.new_context(base_url=origin, locale="en-US")
        check(context.request.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}))
        page = context.new_page()
        page.goto("/users/sign_in" if upgrade else "/", wait_until="domcontentloaded")
        assert page.evaluate("window.isSecureContext")
        page.locator('input[name="user[email]"]').fill(email)
        page.locator('input[name="user[password]"]').fill(password)
        if not upgrade:
            page.locator('input[name="user[password_confirmation]"]').fill(password)
        action = "/users/sign_in" if upgrade else "/setup"
        with page.expect_response(lambda r: r.request.method == "POST" and r.url == origin + action) as event:
            page.locator(f'form[action="{action}"] [type="submit"]').first.click()
        assert event.value.status in (302, 303)
        page.goto("/users/edit", wait_until="domcontentloaded")

    login = check(client.post("/api/v1/auth/login", data={"email": email, "password": password})).json()
    token = login["api_key"]
    assert token and login["email"] == email
    if record.exists():
        assert token == record.read_text()
    else:
        record.write_text(token)
    if phase == "initial":
        check_key_form(page, token)
        browser.close()
    api = pw.request.new_context(base_url=origin, extra_http_headers={"Authorization": f"Bearer {token}"}, max_redirects=0)
    check(api.get("/api/v1/users/me"))
    if phase == "initial":
        check(api.patch("/api/v1/settings/mobile", data={"settings": {"batch_size": 37}}))
    assert check(api.get("/api/v1/settings/mobile")).json()["settings"]["batch_size"] == 37

    def points():
        return {(float(p["longitude"]), float(p["latitude"])) for p in check(api.get("/api/v1/points")).json()}

    expected = {(13.38, 52.51)} if upgrade else set()
    if phase == "initial":
        assert points() == expected
        feature = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [13.381, 52.511]},
                   "properties": {"timestamp": "2026-01-02T03:05:05Z", "device_id": "Dawarich iOS",
                                  "horizontal_accuracy": 5, "battery_level": 0.8}}
        uploaded = check(api.post("/api/v1/points", data={"locations": [feature]}))
        assert len(uploaded.json()["data"]) == 1
        feature["geometry"]["coordinates"] = [13.382, 52.512]
        feature["properties"]["timestamp"] = "2026-01-02T03:06:05Z"
        batch = check(api.post("/api/v1/overland/batches", data={"locations": [feature]}), 201)
        assert batch.json()["result"] == "ok"
    expected.add((13.382, 52.512))
    expected.add((13.381, 52.511))
    for _ in range(20):
        if points() == expected:
            break
        time.sleep(1)
    assert points() == expected
    print(f"{phase}: verified sign-in, API key, mobile settings and {len(expected)} saved point(s)")
