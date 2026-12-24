"""Exercise both sign-in screens and a workspace without connecting an AI account."""
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


def verify_kwant(context, page, token, phase):
    api = context.request
    ready = api.get("/api/ready").json()
    assert ready["ready"] and ready["version"] == "0.12.38"
    assert all(ready["checks"][part]["ok"] for part in ("db", "vault", "scheduler"))
    status = api.get("/api/auth/status").json()
    assert status["auth_required"] and not status["authenticated"]
    assert token not in status["signin_hint"]
    assert api.get("/api/spaces").status == 401
    expect(page.get_by_text("Show default credentials", exact=False).first).to_be_visible()
    box = page.locator("#kwnt-token")
    submit = page.get_by_role("button", name="Continue", exact=True)
    box.fill("invalid-fixture-token")
    submit.click()
    expect(box).to_have_attribute("aria-invalid", "true")
    assert api.get("/api/spaces").status == 401
    box.fill(token)
    submit.click()
    expect(box).to_have_count(0)
    expect(page.get_by_text("Mission board", exact=True).first).to_be_visible()
    assert api.get("/api/auth/status").json()["person_authenticated"]
    session = next(c for c in context.cookies() if c["name"] == "kwnt_token")
    assert session["httpOnly"] and session["sameSite"] == "Strict" and session["value"] != token

    name = "Umbrel test workspace"
    headers = {"Origin": page.evaluate("location.origin")}
    if phase == "install":
        response = api.post("/api/spaces", data={"name": name}, headers=headers)
        assert response.status == 201, response.status
    spaces = api.get("/api/spaces").json()
    assert any(space["is_default"] for space in spaces)
    assert sum(s["name"] == name for s in spaces) == 1
    assert api.delete("/api/auth/session", headers=headers).status == 204
    assert api.get("/api/spaces").status == 401
    print(f"{phase} - sign-in, workspace, readiness and logout passed")


def main():
    domain, phase = sys.argv[1:]
    owner, token = (sys.stdin.readline().strip() for _ in range(2))
    assert len(token) >= 16 and owner and owner != token
    base = f"https://{domain}"
    origin = base + ":18799"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
        context.route("**/*", lambda route: route.continue_() if urlparse(route.request.url).hostname == domain else route.abort())
        api = context.request
        for path in ("/", "/api/ready", "/api/auth/status", "/api/spaces"):
            response = api.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = context.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name="Open kwant", exact=True).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify_kwant(context, page, token, phase)
        browser.close()


if __name__ == "__main__":
    main()
