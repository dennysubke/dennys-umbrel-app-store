"""Use the real onboarding UI and persist an inactive job without any media credentials."""
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28409"
owner, admin = [sys.stdin.readline().strip() for _ in range(2)]
expect.set_options(timeout=30000)


def verify(page):
    api = page.context.request
    first = phase == "install"
    assert api.get("/api/health/live").json()["status"] == "ok"
    status = api.get("/api/auth/status").json()
    assert status["auth_setup_complete"] == (not first)
    assert not status["allow_registration"]
    label = "Create Admin Account" if first else "Sign In"
    expect(page.get_by_role("heading", name=label)).to_be_visible()
    page.locator("#login-username").fill("cinema")
    page.locator("#login-password").fill(admin)
    with page.expect_response(lambda r: r.url == origin + "/api/auth/login") as login:
        page.get_by_role("button", name=label).click()
    assert login.value.ok and login.value.json()["role"] == "admin"
    auth = {"Authorization": "Bearer " + login.value.json()["access_token"]}
    expect(page).to_have_url(origin + "/setup")
    page.get_by_role("button", name="Start Setup").click()
    for service in ["Jellyfin", "Plex", "Emby"]:
        expect(page.get_by_role("button", name="Select " + service)).to_be_visible()
    assert api.post("/api/auth/setup", data={}).status == 403
    assert api.get("/api/jobs").status == 401
    # Exercise SQLite and the scheduler without sending any requests to a provider.
    job = dict(name="Friday movies", media_type="movie", job_type="discover",
               filters={}, schedule_type="cron", schedule_value="0 19 * * 5",
               enabled=False, delivery_mode="manual", max_results=3,
               max_pending_approvals_per_user=2)
    if first:
        result = api.post("/api/jobs", headers=auth, data=job)
        assert result.status == 201, result.status
    saved = api.get("/api/jobs", headers=auth).json()["jobs"]
    matches = [item for item in saved if item["name"] == job["name"]]
    assert len(matches) == 1
    for key in ["enabled", "schedule_value", "delivery_mode", "max_results", "max_pending_approvals_per_user"]:
        assert matches[0][key] == job[key], key
    page.reload()
    expect(page.get_by_role("button", name="Start Setup")).to_be_visible()
    print("Verified sign-in, session renewal, media choices and paused job on", phase)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    for path in ("/", "/setup", "/api/auth/status", "/api/jobs"):
        response = context.request.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open SuggestArr").click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    verify(page)
    browser.close()
