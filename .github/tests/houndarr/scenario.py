"""Check setup, secure sessions and scheduler behavior without contacting indexers."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    key = fixture / "admin"
    new = phase == "install"
    if new:
        key.write_text(secrets.token_hex(18))
        key.chmod(0o600)
    origin = page.evaluate("location.origin")
    assert page.request.get("/api/health", max_redirects=0).ok
    assert origin.startswith("https://")
    for route in (["/setup", "/login"] if new else ["/login"]):
        response = page.goto(route)
        assert response.ok and page.url == origin + route
        form = page.locator("form[data-auth-form]")
        assert form.evaluate("f => [f.method, f.action]") == ["post", origin + route]
        form.locator('[name="username"]').fill("operator")
        form.locator('[name="password"]').fill(key.read_text())
        if route == "/setup":
            form.locator('[name="password_confirm"]').fill(key.read_text())
        with page.expect_response(lambda r: r.request.method == "POST" and r.url == origin + route) as sent:
            form.locator('button[type="submit"]').click()
        assert sent.value.status == 303
        page.wait_for_url(origin + ("/login" if route == "/setup" else "/"))
    cookies = {c["name"]: c for c in page.context.cookies(origin)}
    session = cookies["houndarr_session"]
    assert session["httpOnly"] and session["secure"]
    settings = page.context.new_page()
    assert settings.goto("/settings").ok and settings.url == origin + "/settings"
    page.close()
    settings.locator('[hx-get="/settings/instances/add-form"]:visible').first.click()
    expect(settings.locator('input[name="url"]:visible').first).to_be_visible()
    api = settings.request
    status = api.get("/api/status").json()
    assert status["instances"] == [] and status["recent_searches"] == []
    assert isinstance(api.get("/api/logs").json(), list)
    result = api.post("/api/instances/1/run-now", headers={"X-CSRF-Token": cookies["houndarr_csrf"]["value"]})
    assert result.status == 404 and result.json()["detail"] == "Instance not found"
    print(f"{phase}: Houndarr account dashboard logs and scheduler guard verified")
