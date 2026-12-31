"""Exercise an isolated InvenTree installation through the real Umbrel proxy."""
import os
from pathlib import Path
import re
import sys
from playwright.sync_api import sync_playwright


def verify(page, origin, password, state, first):
    api = page.context.request
    media = "/media/umbrel-check.txt"
    page.get_by_label("login-username").fill("admin")
    assert api.get(media, max_redirects=0).status in (401, 403)
    page.get_by_label("login-password").fill(password)
    page.get_by_role("button", name=re.compile(r"^Log in$", re.I)).click()
    page.wait_for_url(re.compile(r"/web(/home)?/?(\?.*)?$"))
    assert api.get("/auth/", max_redirects=0).status == 200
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
