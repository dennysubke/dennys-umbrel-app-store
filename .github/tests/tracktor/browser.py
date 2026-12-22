"""Check the first owner's setup, garage, files and saved provider across a restart."""
import sys

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28391"
owner, password = (sys.stdin.readline().strip() for _ in range(2))
first = phase == "install"
attachment = b"Oil service at 12000 km"
headers = {"Origin": origin}

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ("/", "/api/auth", "/api/vehicles", "/api/files/receipt.txt"):
        response = api.get(path, max_redirects=0, timeout=10000)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/api/health").json()["success"]
    status = api.get("/api/auth").json()["data"]
    assert not status["isAuthDisabled"] and not status["isAuthenticated"]
    assert status["hasUsers"] == (not first)
    page = context.new_page()
    page.set_default_timeout(30000)
    page.goto("/", wait_until="networkidle")
    if first:
        section = page.locator("#auth-register-form")
        section.locator("#email").fill("Driver")
        section.locator("#password").fill(password)
        section.locator("#confirm-password").fill(password)
        with page.expect_response("**/api/auth/register") as signup:
            section.get_by_role("button", name="Sign up").click()
        assert signup.value.status == 201
    page.wait_for_url("**/login", wait_until="networkidle")
    assert api.get("/api/vehicles").status == 401
    assert api.post("/api/auth/register", headers=headers,
                    data={"username": "Second", "password": password}).status == 403
    section = page.locator("#auth-login-form")
    section.locator("#email").fill("Driver")
    section.locator("#password").fill(password)
    section.get_by_role("button", name="Login").click()
    page.wait_for_url("**/dashboard")
    expect(page.get_by_role("button", name="Add Vehicle").first).to_be_visible()
    session = next(c for c in context.cookies(origin) if c["name"] == "session")
    assert session["secure"] and session["httpOnly"]
    print("Owner login and registration lock passed on", phase)

    if first:
        assert api.get("/api/vehicles").json()["data"] == []
        upload = api.post("/api/files", headers=headers, multipart={
            "file": {"name": "receipt.txt", "mimeType": "text/plain", "buffer": attachment}
        })
        assert upload.ok, upload.status
        filename = upload.json()["data"]["filename"]
        vehicle = {"id": None, "make": "Toyota", "model": "Corolla", "year": 2022,
                   "licensePlate": "TEST-123", "vin": None, "color": "#155dfc",
                   "odometer": 12000, "fuelType": "petrol", "vehicleType": "car",
                   "customFields": {"Receipt": filename}}
        assert api.post("/api/vehicles", headers=headers, data=vehicle).status == 201
        # The disabled fixture never sends a notification.
        provider = {"type": "gotify", "name": "Offline", "channels": ["reminder"],
                    "isEnabled": False, "config": {"type": "gotify",
                    "serverUrl": "https://example.invalid", "appToken": "tracktor-test-value"}}
        assert api.post("/api/notification-providers", headers=headers, data=provider).status == 201
    car, = api.get("/api/vehicles").json()["data"]
    assert (car["make"], car["model"], car["odometer"]) == ("Toyota", "Corolla", 12000)
    resource = "/api/files/" + car["customFields"]["Receipt"]
    assert api.get(resource).body() == attachment
    saved, = api.get("/api/notification-providers").json()["data"]
    assert not saved["isEnabled"] and saved["config"]["appToken"] == "tracktor-test-value"
    page.goto("/garage", wait_until="networkidle")
    expect(page.get_by_text("Toyota Corolla", exact=True).first).to_be_visible()
    assert api.delete("/api/auth", headers=headers).ok
    assert api.get(resource).status == 401
    print("Garage, upload, notification settings and logout passed on", phase)
    browser.close()
