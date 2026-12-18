"""Test the Umbrel owner and a media server in independent sessions."""
import sys
from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
owner, password, key = sys.stdin.read().splitlines()
dashboard = f"https://{domain}"
origin = f"{dashboard}:18496"
first = phase == "install"
hook = "/v1/api/webhook"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    server = pw.request.new_context(base_url=origin)
    for route in ["/", "/v1/api/system/auth/has_user", "/v1/api/backends", "/v1/api/history"]:
        assert server.get(route, max_redirects=0).status in (302, 303, 307, 401, 403), route
    assert server.post(hook, max_redirects=0).status == 400
    assert server.get(hook, headers={"X-ApiKey": "invalid"}, max_redirects=0).status == 401
    assert server.get(hook, headers={"X-ApiKey": key}, max_redirects=0).status == 200
    print("Verified private management routes and API key enforcement on the webhook")

    assert client.post(dashboard + "/trpc/user.login", data={"password": owner},
                       headers={"Origin": dashboard}).ok
    health = client.get("/v1/api/system/healthcheck")
    assert health.json()["status"] == "ok" and health.headers["x-application-version"] == "v1.11.1"
    assert client.get("/v1/api/system/auth/has_user").status == (204 if first else 200)
    assert client.get("/v1/api/backends").status == 400

    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("#user-id").fill("viewer")
    page.locator("#user-password").fill(password)
    if first:
        page.locator('input[name="confirmation"]').fill(password)
    with page.expect_response("**/v1/api/system/auth/login") as login:
        page.get_by_role("button", name="Create account" if first else "Sign in", exact=True).click()
    assert login.value.ok
    expect(page.get_by_role("heading", name="Overview", exact=True).first).to_be_visible(timeout=30000)
    headers = {"Authorization": "Token " + login.value.json()["token"]}
    assert client.get("/v1/api/system/scheduler", headers=headers).json()["status"] is True
    assert client.get("/v1/api/backends", headers=headers).json() == []
    page.goto("/backends", wait_until="domcontentloaded")
    expect(page.get_by_role("button", name="Add Backend").first).to_be_enabled(timeout=30000)
    assert client.post("/v1/api/system/auth/signup", data={}).status == 403
    print("Verified HTTPS login, scheduler and backend setup after", phase)
    server.dispose()
    browser.close()
