"""Exercise a new installation and a cold restart through Umbrel HTTPS."""
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28402"
owner = sys.stdin.readline().strip()
password = sys.stdin.readline().strip()
email = "owner@example.invalid"
playlist = "Weekend watchlist"
expect.set_options(timeout=45000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for target in ("/", "/api/auth/register/status", "/api/version/server", "/live/hls/sample"):
        res = client.get(target, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], target
    assert client.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open TypeType").click()
        page.wait_for_url(origin + "/**")
    assert urlsplit(page.url).netloc == domain + ":28402"
    print("Umbrel login and HTTPS verified")

    def get(path, headers=None):
        response = client.get("/api/" + path, headers=headers)
        assert response.ok, (path, response.status)
        return response.json()

    for component in ("web", "server", "token", "downloader", "live"):
        version = get("version/" + component)["version"]
        print(component, version)
        assert version.lstrip("v") == "1.24.1", component
    assert get("instance")["twitch"]["enabled"] is True
    assert get("health")["status"] == "ok"
    status = get("auth/register/status")
    assert status["bootstrapAvailable"] == (phase == "install")
    if phase == "install":
        page.goto("/register", wait_until="domcontentloaded")
        form = page.locator('form:has(input[autocomplete="new-password"])')
        expect(form).to_be_visible()
        form.locator('input[autocomplete="name"]').fill("UmbrelOwner")
        form.locator('input[type="email"]').fill(email)
        form.locator('input[type="password"]').fill(password)
        with page.expect_response(lambda r: r.request.method == "POST" and
                                  urlsplit(r.url).path == "/api/auth/register") as pending:
            form.locator('button[type="submit"]').click()
        result = pending.value
        assert result.ok, result.status
        assert not get("auth/register/status")["bootstrapAvailable"]
        print("Created the first user through the web form")
    else:
        result = client.post("/api/auth/login", headers={"Origin": origin},
                             data={"email": email, "password": password})
        assert result.ok, result.status
    assert any(c["name"] == "refresh_token" and c["secure"] and c["httpOnly"]
               for c in context.cookies(origin))
    headers = {"Authorization": "Bearer " + result.json()["accessToken"], "Origin": origin}
    assert get("auth/me", headers)["role"] == "admin"
    if phase == "install":
        created = client.post("/api/playlists", data={"name": playlist}, headers=headers)
        assert created.status == 201, created.status
    assert any(p["name"] == playlist for p in get("playlists", headers))
    print("Verified admin role, secure cookie and saved playlist on", phase)
    browser.close()
