"""Exercise an isolated InvenTree installation through the real Umbrel proxy."""
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright


def verify(page, origin, password, state, first):
    api = page.context.request
    media = "/media/umbrel-check.txt"
    # Log only status codes and endpoint names from this disposable instance.
    def observe(response):
        path = urlparse(response.url).path
        if path.startswith("/api/") and (response.status >= 400 or path == "/api/user/me/"):
            print("API", path[:70], response.status)

    page.on("response", observe)
    page.on("requestfailed", lambda r: print("Request failed", urlparse(r.url).path[:70]))
    page.on("pageerror", lambda e: print("Browser exception", e.name))
    # The login form can render while InvenTree is still setting its cookies.
    page.wait_for_function("""() => performance.getEntriesByType('resource').some(
        entry => new URL(entry.name).pathname === '/api/auth/v1/config' && entry.responseEnd > 0)""")
    page.get_by_label("login-username").fill("admin")
    assert api.get(media, max_redirects=0).status in (401, 403)
    page.get_by_label("login-password").fill(password)
    with page.expect_response(lambda r: r.request.method == "POST"
                              and urlparse(r.url).path.rstrip("/") == "/api/auth/v1/auth/login") as login:
        page.get_by_role("button", name=re.compile(r"^Log in$", re.I)).click()
    print("Login response status", login.value.status)
    assert login.value.ok and login.value.json()["meta"]["is_authenticated"]
    page.locator('[aria-label="navigation-menu"]').wait_for(state="visible")
    auth = api.get("/auth/", max_redirects=0)
    print("Session check", auth.status)
    assert auth.status == 200
    me = api.get("/api/user/me/")
    print("Profile status", me.status)
    assert me.ok and me.json()["username"] == "admin"
    assert me.json()["is_superuser"] and me.json()["profile"] is not None
    print("Verified InvenTree sign-in and the Umbrel login gate")
    response = api.get(media, max_redirects=0)
    assert response.status == 200 and response.body() == b"protected\n", response.status
    assert "attachment" in response.headers["content-disposition"]
    print("Verified media access for anonymous and signed-in sessions")

    def create(path, data):
        csrf = next(c["value"] for c in page.context.cookies(origin) if c["name"] == "csrftoken")
        result = api.post(path, data=data, headers={
            "X-CSRFToken": csrf, "Origin": origin, "Referer": origin + "/web/"
        })
        assert result.status == 201, (path, result.status)
        return str(result.json()["pk"])

    if first:
        category = create("/api/part/category/", {"name": "Workshop", "description": "Components"})
        pk = create("/api/part/", {"name": "LED", "description": "Green LED", "category": int(category)})
        state.write_text(pk)
    part = api.get(f"/api/part/{state.read_text()}/")
    assert part.status == 200 and part.json()["description"] == "Green LED"
    print("Verified persisted inventory record")
    # Exercise the actual inventory view, including session reuse on full navigation.
    page.goto(f"/web/part/{state.read_text()}/details", wait_until="domcontentloaded")
    page.get_by_text("Green LED", exact=False).first.wait_for(state="visible")
    print("Verified the part in the InvenTree browser interface")


def main():
    domain, phase, fixture = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    owner, initial = (sys.stdin.readline().strip() for _ in range(2))
    base = "https://" + domain
    origin = base + ":8497"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US")
        api = ctx.request
        redirect = api.get("/", max_redirects=0)
        assert redirect.status in (301, 302, 303, 307, 308) and "/app-auth" in redirect.headers["location"]
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify(page, origin, initial, Path(fixture) / "part-id", phase == "install")
        browser.close()


if __name__ == "__main__":
    main()
