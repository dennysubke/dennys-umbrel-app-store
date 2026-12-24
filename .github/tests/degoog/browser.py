"""Exercise degoog behind the Umbrel login on a disposable device."""
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


def verify_degoog(context, page, token, phase):
    api = context.request
    origin = page.evaluate("location.origin")
    assert api.get("/readyz").json()["ok"]
    assert origin + "/search?q={searchTerms}" in api.get("/opensearch.xml").text()
    assert api.get("/api/settings/auth").json() == {"required": True, "valid": False}
    assert api.get("/api/store/items").status == 401
    assert api.patch("/api/server-settings", data={"wizard": True}).status == 401

    expect(page.locator("#search-input")).to_be_visible()
    if phase == "install":
        expect(page.get_by_text("Welcome to Degoog", exact=True)).to_be_visible()

    page.goto("/settings", wait_until="domcontentloaded")
    box = page.locator("#settings-auth-input")
    box.fill("wrong-fixture-password")
    box.press("Enter")
    expect(page.locator("#settings-auth-error")).not_to_be_empty()
    assert api.get("/api/store/items").status == 401
    box.fill(token)
    box.press("Enter")
    expect(box).to_have_count(0)
    assert api.get("/api/settings/auth").json()["valid"]
    cookie = next(c for c in context.cookies() if c["name"] == "settings-token")
    assert cookie["httpOnly"] and cookie["sameSite"] == "Strict" and cookie["value"] != token

    upstream = "https://github.com/degoog-org/official-extensions.git"
    items = api.get("/api/store/items").json()["items"]
    wiki = next(item for item in items if item["repoUrl"] == upstream and item["path"] == "engines/wikipedia")
    if phase == "install":
        assert not wiki["installed"]
        headers = {"Origin": origin}
        data = {"repoUrl": upstream, "itemPath": wiki["path"], "type": "engine"}
        assert api.post("/api/store/install", data=data, headers=headers).json()["ok"]
        assert api.patch("/api/server-settings", data={"wizard": True}, headers=headers).json()["wizard"]
    else:
        assert wiki["installed"]
        assert api.get("/api/server-settings").json()["wizard"]
    entries = api.get("/api/engines").json()["engines"]
    assert sum(e["displayName"] == "Wikipedia" for e in entries) == 1
    page.goto("/settings/engines", wait_until="domcontentloaded")
    expect(page.get_by_text("Wikipedia", exact=True).first).to_be_visible()
    print(f"{phase} - Umbrel login, degoog password, OpenSearch and Wikipedia engine passed")


def main():
    domain, phase = sys.argv[1:]
    owner, token = (sys.stdin.readline().strip() for _ in range(2))
    assert len(token) >= 16 and owner and owner != token
    base = f"https://{domain}"
    origin = base + ":14444"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
        context.route("**/*", lambda route: route.continue_() if urlparse(route.request.url).hostname == domain else route.abort())
        api = context.request
        for path in ("/", "/readyz", "/api/settings/auth", "/api/store/items", "/opensearch.xml"):
            response = api.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = context.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name="Open degoog", exact=True).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify_degoog(context, page, token, phase)
        browser.close()


if __name__ == "__main__":
    main()
