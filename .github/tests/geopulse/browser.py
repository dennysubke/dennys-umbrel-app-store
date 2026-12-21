"""Exercise the real HTTPS proxy with a browser and an independent GPS client."""
import base64
import secrets
import sys
import time
from pathlib import Path
from playwright.sync_api import expect, sync_playwright


domain, phase, directory = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:53946"
owner, password = sys.stdin.read().splitlines()
fixture = Path(directory)
expect.set_options(timeout=35000)


def checked(response):
    assert response.ok, (response.url, response.status)
    return response


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for route in ["/", "/api/v1/registrations", "/api/v1/gps/sources", "/api/v1/gps/points", "/api/v1/users/me"]:
        response = api.get(route, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], route
    checked(api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}))
    assert checked(api.get("/api/v1/system/health")).json()["database"] == "UP"
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
    page = context.new_page()
    page.goto("/login", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.locator("#email")).to_be_visible()
    expect(page.locator("a[href='/register']")).to_be_visible()
    print("Verified HTTPS, Umbrel login and the GeoPulse sign-in page")
    headers = {"Origin": origin}
    account = {"email": "traveler@example.com", "password": password}
    if phase == "install":
        checked(api.post("/api/v1/registrations", data=dict(account, fullName="Traveler", timezone="UTC"), headers=headers))
    user = checked(api.post("/api/v1/auth/sessions", data=account, headers=headers)).json()["user"]
    assert user["email"] == account["email"]
    assert user["role"] == "ADMIN"
    assert any(c["name"] == "gp_session" and c["httpOnly"] and c["secure"] for c in context.cookies())
    checked(api.get("/api/v1/users/me"))
    print("Verified GeoPulse account and secure session")
    tracker = pw.request.new_context(base_url=origin)
    endpoint = "/api/v1/gps/ingest/owntracks"
    point = {"_type": "location", "topic": "owntracks/testphone/device", "tid": "gp",
             "acc": 5, "lat": 48.8584, "lon": 2.2945, "tst": int(time.time()) - 10}
    rejected = tracker.post(endpoint, data=point, max_redirects=0)
    assert rejected.status in (401, 403), rejected.status
    if phase == "install":
        secret = secrets.token_hex(18)
        source = {"type": "OWNTRACKS", "connectionType": "HTTP", "username": "testphone", "password": secret,
                  "filterInaccurateData": False, "enableDuplicateDetection": False}
        checked(api.post("/api/v1/gps/sources", data=source, headers=headers))
        credentials = base64.b64encode(("testphone:" + secret).encode()).decode()
        upload = tracker.post(endpoint, data=point, headers={"Authorization": "Basic " + credentials}, max_redirects=0)
        assert upload.status == 200 and upload.json() == [], upload.status
        print("Verified authenticated OwnTracks upload without a browser session")
        (fixture / "user-id").write_text(str(user["userId"]))
    assert str(user["userId"]) == (fixture / "user-id").read_text()
    assert "OWNTRACKS" in checked(api.get("/api/v1/gps/sources")).text()
    print("Verified tracker configuration after", phase)
    tracker.dispose()
    browser.close()
