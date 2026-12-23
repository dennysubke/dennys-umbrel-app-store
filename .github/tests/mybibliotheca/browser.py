"""Install a private library, record a session and check both after a restart."""
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


def verify(page, first, password):
    page.goto("/", wait_until="domcontentloaded")
    if first:
        page.wait_for_url("**/onboarding/step/1")
        page.locator('[name="username"]').fill("Robin")
        page.locator('[name="email"]').fill("reader@example.com")
        page.locator('[name="password"]').fill(password)
        page.locator('[name="password2"]').fill(password)
        page.locator('button[type="submit"]').click()
        page.wait_for_url("**/onboarding/step/2")
        page.locator("#google_skip_ack").check()
        page.locator('button[type="submit"]').click()
        page.wait_for_url("**/onboarding/step/3")
        expect(page.locator("#option_fresh")).to_be_checked()
        page.locator('button[type="submit"]').click()
        page.wait_for_url("**/onboarding/step/5")
        page.once("dialog", lambda dialog: dialog.accept())
        page.locator("#create-library-btn").click()
        print("Submitted first-run setup without a Google key")
    else:
        page.wait_for_url("**/auth/login*")
        page.locator('#username').fill("Robin")
        page.locator('#password').fill(password)
        page.locator('#submit').click()
        print("Signed in again in a fresh browser session")

    page.wait_for_url("**/books/library*")
    expect(page.locator(".navbar-brand")).to_have_text("MyBibliotheca")
    status = page.request.get("/auth/setup/status").json()
    assert status["setup_completed"] and status["user_count"] == 1
    assert status["persistence_backend"] == "postgres" and status["database_connected"]
    csrf = page.locator('meta[name="csrf-token"]').first.get_attribute("content")

    def submit(path, **form):
        response = page.request.post(path, headers={"Accept": "application/json"},
                                     form={"csrf_token": csrf, **form})
        assert response.ok, (path, response.status)
        return response.json()

    title = "The Secret Garden"
    if first:
        assert submit("/books/add_book_manual", title=title, author="Frances Hodgson Burnett",
                      page_count="320", reading_status="reading")["success"]
    books = page.request.get("/api/user/books").json()["books"]
    book, = books
    assert book["title"] == title
    if first:
        assert submit("/reading-logs/create", book_id=book["id"], pages_read="16",
                      minutes_read="25", notes="The hidden door")["status"] == "success"
    page.goto("/books/library")
    expect(page.get_by_text(title, exact=True).first).to_be_visible()
    page.goto("/reading-logs/my-logs")
    expect(page.locator("body")).to_contain_text(title)
    expect(page.locator("body")).to_contain_text("The hidden door")
    print("Verified PostgreSQL, the library entry and reading log")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("/stats/reading-journey")
    patterns = page.get_by_role("button", name="Patterns")
    patterns.click()
    expect(page.locator(".calendar-container.pattern-weekends")).to_be_visible()
    patterns.click()
    page.locator(".calendar-log").first.click()
    expect(page.locator("#logDetailsModal")).to_contain_text("The hidden door")
    assert not errors, errors
    print("Verified calendar controls and the saved session note")


def main():
    domain, phase = sys.argv[1:]
    base = f"https://{domain}"
    origin = f"{base}:28416"
    owner, password = [sys.stdin.readline().strip() for _ in range(2)]
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False, args=["--no-proxy-server"])
        context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 900})
        context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
        for path in ("/", "/onboarding/step/1", "/api/user/books"):
            response = context.request.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                    headers={"Origin": base}).ok
        page = context.new_page()
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name="Open MyBibliotheca").click()
            page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify(page, phase == "install", password)
        browser.close()


if __name__ == "__main__":
    main()
