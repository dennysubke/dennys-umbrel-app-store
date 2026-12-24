"""Test the first user, a private draft and an upload without linking a social account."""
import sys
import time
from urllib.parse import unquote, urlparse

from playwright.sync_api import expect, sync_playwright


EMAIL = "editor@example.invalid"
DRAFT = "Our December photo diary"


def verify_mixpost(context, page, password, origin, phase, version):
    api = context.request
    initial = phase == "install"
    page.wait_for_url(origin + ("/installation" if initial else "/login"))
    if initial:
        page.locator("#name").fill("Test Editor")
        page.locator("#password_confirmation").fill(password)
    else:
        expect(page.get_by_text("Forgot your password?")).to_have_count(0)
    page.locator("#email").fill(EMAIL)
    page.locator("#password").fill(password)
    page.get_by_role("button", name="Create account" if initial else "Log in", exact=True).click()
    page.wait_for_url(origin + "/")
    expect(page.get_by_text("New post", exact=True).first).to_be_visible()
    print(f"{phase} - signed in to Mixpost")
    session = next(c for c in context.cookies() if c["name"] == "__Host-denny-mixpost")
    assert session["secure"] and session["httpOnly"]
    assert api.get("/installation", max_redirects=0).headers["location"].rstrip("/") == origin

    def headers():
        csrf = next(c for c in context.cookies() if c["name"] == "XSRF-TOKEN")
        return {"Origin": origin, "Accept": "application/json", "X-XSRF-TOKEN": unquote(csrf["value"])}

    if initial:
        # Only exercise Mixpost's built-in OAuth registration. No external API or user account.
        generated = api.post("/admin/services/generate-bluesky-private-key", headers=headers())
        assert generated.ok
        settings = {"active": True, "configuration": {"private_key": generated.json()["private_key"]}}
        saved = api.put("/admin/services/bluesky", data=settings, headers=headers(), max_redirects=0)
        assert saved.status in (302, 303)
        # Use a small piece of the disposable UI as a test PNG.
        png = page.screenshot(clip={"x": 0, "y": 0, "width": 256, "height": 96})
        upload = api.post("/media/upload", headers=headers(), multipart={
            "file": {"name": "diary.png", "mimeType": "image/png", "buffer": png}
        })
        assert upload.ok, upload.status
        draft = api.post("/posts/store", headers=headers(), max_redirects=0, data={
            "accounts": [], "tags": [],
            "versions": [{"is_original": True, "account_id": 0,
                          "content": [{"body": DRAFT, "media": [upload.json()["id"]]}]}],
        })
        assert draft.status in (302, 303) and draft.headers["location"].startswith(origin + "/posts/")
        print("Saved one image and an unpublished draft")

    media = api.get("/media/fetch/uploaded", headers=headers()).json()["data"]
    assert len(media) == 1 and media[0]["url"].startswith(origin + "/storage/")
    assert api.get(media[0]["url"]).body().startswith(b"\x89PNG")
    for path, component in (("/calendar", "Calendar"), ("/posts", "Posts/Index"),
                            ("/admin/services", "Services"), ("/analytics", "Analytics")):
        response = api.get(path, headers={"X-Inertia": "true", "X-Inertia-Version": version, "X-Requested-With": "XMLHttpRequest"})
        assert response.ok, (path, response.status)
        data = response.json()
        assert data["component"] == component, (path, data["component"])
        assert data["props"]["mixpost"]["version"].startswith("3.0.1")
        if path == "/posts":
            posts = data["props"]["posts"]["data"]
            assert len(posts) == 1 and posts[0]["versions"][0]["content"][0]["body"] == DRAFT
    # Wait for the real minute scheduler to run on the disposable host.
    status_headers = {"X-Inertia": "true", "X-Inertia-Version": version, "X-Requested-With": "XMLHttpRequest"}
    for _ in range(28):
        status = api.get("/admin/system/status", headers=status_headers)
        assert status.ok, status.status
        props = status.json()["props"]
        if props["health"]["last_scheduled_run"]["variant"] == "success":
            break
        time.sleep(3)
    else:
        print("Scheduler check", props["tech"]["cache_driver"], props["health"]["last_scheduled_run"])
        raise AssertionError("Scheduler has not run")
    assert props["health"]["horizon_status"] == "Active"
    assert props["health"]["debug"] is False
    print(f"{phase} - media, draft, calendar, provider settings, analytics and scheduler passed")


def main():
    domain, phase, version = sys.argv[1:]
    owner, password = (sys.stdin.readline().strip() for _ in range(2))
    base = f"https://{domain}"
    origin = base + ":14445"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        context = browser.new_context(base_url=origin, locale="en-US", timezone_id="Europe/Berlin",
                                      service_workers="block")
        context.route("**/*", lambda route: route.continue_() if urlparse(route.request.url).hostname == domain else route.abort())
        api = context.request
        for path in ("/", "/installation", "/media", "/admin/services", "/posts", "/callback/bluesky"):
            response = api.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        for path in ("/bluesky/oauth/client-metadata.json", "/bluesky/oauth/jwks"):
            response = api.get(path, max_redirects=0)
            if phase == "install":
                assert response.status == 403, (path, response.status)
            elif path.endswith("/jwks"):
                assert response.ok
                key = response.json()["keys"][0]
                assert key["use"] == "sig" and "d" not in key
            else:
                assert response.ok
                metadata = response.json()
                assert metadata["client_id"] == origin + path
                assert metadata["jwks_uri"] == origin + "/bluesky/oauth/jwks"
                assert metadata["redirect_uris"] == [origin + "/callback/bluesky"]
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = context.new_page()
        page.set_default_timeout(45000)
        page.on("response", lambda r: print("HTTP", r.status, urlparse(r.url).path) if r.status >= 400 else None)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name="Open Mixpost", exact=True).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify_mixpost(context, page, password, origin, phase, version)
        browser.close()


if __name__ == "__main__":
    main()
