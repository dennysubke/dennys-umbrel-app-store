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


with sync_playwright() as pw:
    # No Umbrel cookies. This context makes the same requests as a native client.
    client = pw.request.new_context(base_url=origin, max_redirects=0)
    health = check(client.get("/api/v1/health"))
    print("Server version", health.headers.get("x-dawarich-version"))
    assert health.json()["status"] == "ok"
    check(client.get("/api/v1/points"), 401)
    for route in ["/", "/setup/new"]:
        assert client.get(route).status in (302, 303, 307, 308, 401, 403)

    if not upgrade and phase == "initial":
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        context = browser.new_context(base_url=origin, locale="en-US")
        check(context.request.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}))
        page = context.new_page()
        page.goto("/", wait_until="domcontentloaded")
        assert page.evaluate("window.isSecureContext")
        page.locator('input[name="user[email]"]').fill(email)
        page.locator('input[name="user[password]"]').fill(password)
        page.locator('input[name="user[password_confirmation]"]').fill(password)
        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/setup")) as event:
            page.locator('form[action="/setup"] [type="submit"]').first.click()
        assert event.value.status in (302, 303)
        browser.close()
        print("Created the first administrator through the browser")

    login = check(client.post("/api/v1/auth/login", data={"email": email, "password": password})).json()
    token = login["api_key"]
    assert token and login["email"] == email
    if record.exists():
        assert token == record.read_text()
    else:
        record.write_text(token)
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
    expected.add((13.381, 52.511))
    for _ in range(20):
        if points() == expected:
            break
        time.sleep(1)
    assert points() == expected
    print(f"{phase}: verified sign-in, API key, mobile settings and {len(expected)} saved point(s)")

    if not upgrade and phase == "restarted" and os.uname().machine == "x86_64":
        import datetime as dt
        out = Path(folder) / "screens"
        out.mkdir(exist_ok=True)
        seed = api.post("/api/v1/demo_data", data={}, timeout=120000)
        print("Demo data status", seed.status)
        browser = pw.chromium.launch(args=["--no-proxy-server", "--enable-unsafe-swiftshader"])
        context = browser.new_context(base_url=origin, locale="en-US", color_scheme="dark", viewport={"width": 1440, "height": 684}, device_scale_factor=1.5)
        check(context.request.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}))
        page = context.new_page()
        page.goto("/users/sign_in", wait_until="domcontentloaded")
        page.locator('input[name="user[email]"]').fill(email)
        page.locator('input[name="user[password]"]').fill(password)
        page.locator('form[action="/users/sign_in"] [type="submit"]').first.click()
        page.wait_for_timeout(3500)
        today = dt.date.today()
        period = (today-dt.timedelta(days=7)).isoformat()
        day = (today-dt.timedelta(days=2)).isoformat()
        prague = (today-dt.timedelta(days=18)).isoformat()
        lastmonth = (today-dt.timedelta(days=19)).isoformat()
        for name, url in [('map',f'/map?start_at={period}&end_at={today}'), ('timeline',f'/map?panel=timeline&date={prague}'), ('timeline-alt',f'/map?panel=timeline&date={lastmonth}'), ('regional',f'/map?start_at={lastmonth}&end_at={today}'), ('insights',f'/stats/{today.year}/{today.month}'), ('all','/insights?year=all'), ('calendar','/insights'),('timeline-berlin',f'/map?panel=timeline&date={day}')]:
            page.goto(url, wait_until='domcontentloaded')
            page.wait_for_timeout(5400)
            for label in ['Skip tour', 'Skip', 'Got it', 'Dismiss', 'Close', 'Maybe later']:
                button = page.get_by_role('button', name=label, exact=True).first
                if button.is_visible():
                    button.click(timeout=1500)
            dismiss = page.locator('button[data-action="demo-banner#dismiss"]')
            if dismiss.count() and dismiss.is_visible():
                dismiss.click()
            if name == 'calendar':
                page.mouse.wheel(0, 670)
            page.wait_for_timeout(1300)
            print(name, page.title()[:60])
            if name in ['insights', 'calendar']:
                page.screenshot(path=out / f"{name}-full.png", full_page=True)
            page.screenshot(path=out / f"{name}.png")
        browser.close()
