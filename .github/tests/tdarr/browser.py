"""Check both login gates, node registration and a scan on an isolated test host."""
import sys
import time
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28410"
owner, admin = [sys.stdin.readline().strip() for _ in range(2)]
expect.set_options(timeout=45000)


def verify(page):
    api = page.context.request
    assert api.get("/api/v2/status").ok
    assert api.post("/api/v2/client/search", data={}).status == 401
    page.locator('input[name="username"]').fill("admin")
    page.locator('input[name="password"]').fill(admin)
    with page.expect_response(lambda r: r.url.endswith("/api/v2/public/auth/login")) as login:
        page.locator('input[name="password"]').press("Enter")
    assert login.value.ok
    expect(page.locator(".dash-nodes-grid")).to_contain_text("Umbrel")
    expect(page.get_by_text("3.14.00", exact=True).first).to_be_visible()
    print("Signed in and found the internal node on", phase)

    # A new browser may see a change log and the optional tutorial.
    for _ in range(10):
        modal = page.locator(".tdarr-modal").filter(has_text="Change log")
        if modal.count():
            modal.locator("button").first.click()
        walkthrough = page.get_by_text("X", exact=True)
        if walkthrough.count() and walkthrough.first.is_visible():
            walkthrough.first.click()
        if page.locator(".tdarr-modal").count() == 0:
            break
        page.wait_for_timeout(500)

    if phase == "install":
        page.get_by_text("Libraries", exact=True).first.click()
        page.locator('[data-cy="add-library"]').click()
        folder = page.locator('input[placeholder^="Folder path"]').first

        def save_value(field, value):
            with page.expect_response(lambda r: r.url.endswith("/api/v2/cruddb")
                                      and r.request.method == "POST"
                                      and value in (r.request.post_data or "")) as saved:
                field.fill(value)
                field.press("Tab")
            assert saved.value.ok

        save_value(page.locator('input[name="name"]').first, "Coast")
        save_value(folder, "/media")
        page.locator('[data-cy="library-tab-cache"]').click()
        save_value(folder, "/temp")
        page.locator('[data-cy="library-options-dropdown"]').first.click()
        page.get_by_text("Scan (Find new)", exact=True).first.click()

    # Search queries the database. A new browser on restart cannot reuse cached results.
    page.get_by_text("Search", exact=True).first.click()
    deadline = time.monotonic() + 55
    while not page.get_by_text("coast.mp4", exact=True).count() and time.monotonic() < deadline:
        page.wait_for_timeout(2000)
        page.reload(wait_until="domcontentloaded")
    expect(page.locator("body")).to_contain_text("coast.mp4")
    expect(page.locator("body")).to_contain_text("Coast")
    print("Found indexed library and sample video on", phase)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    for path in ("/", "/api/v2/status", "/api/v2/client/search"):
        response = context.request.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Tdarr").click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    verify(page)
    browser.close()
