"""Exercise a new Faved library on a disposable Umbrel, then reopen it."""
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


BOOKMARKS = b"""<!DOCTYPE NETSCAPE-Bookmark-file-1>
<TITLE>Bookmarks</TITLE><H1>Bookmarks</H1>
<DL><p>
  <DT><H3>Trips</H3>
  <DL><p>
    <DT><H3>Scotland</H3>
    <DL><p>
      <DT><A HREF="https://example.org/ferry">Hebrides ferry times</A>
    </DL><p>
  </DL><p>
</DL><p>"""


def verify_faved(context, page, password, phase):
    def read_json(path):
        return page.evaluate("async path => (await fetch(path)).json()", path)

    if phase == "install":
        page.get_by_role("button", name="Create Database", exact=True).click()
        page.get_by_placeholder("Username", exact=True).fill("reader")
        page.get_by_placeholder("Password", exact=True).fill(password)
        page.get_by_placeholder("Confirm Password", exact=True).fill(password)
        page.get_by_role("button", name="Create User", exact=True).click()
        page.wait_for_url("**/setup/integrations")
        page.get_by_role("button", name="Skip for now", exact=True).click()
        page.locator("#browser-bookmarks-html").set_input_files(
            {"name": "bookmarks.html", "mimeType": "text/html", "buffer": BOOKMARKS}
        )
        page.get_by_role("button", name="Import Browser Bookmarks", exact=True).click()
    else:
        page.wait_for_url("**/login")
        assert page.evaluate("async () => (await fetch('/api/items')).status") == 401
        page.get_by_placeholder("Enter your username").fill("reader")
        page.get_by_placeholder("Enter your password").fill(password)
        page.get_by_role("button", name="Sign in", exact=True).click()

    page.locator('input[name="search"]').fill("Hebrides")
    expect(page.get_by_text("Hebrides ferry times", exact=True).first).to_be_visible()
    expect(page.get_by_text("Faved Demo", exact=True)).to_have_count(0)
    cookies = {c["name"]: c for c in context.cookies()}
    assert cookies["faved-session"]["secure"] and cookies["faved-session"]["httpOnly"]
    assert cookies["CSRF-TOKEN"]["secure"]
    assert read_json("/api/settings/user")["data"]["user"]["username"] == "reader"
    tags = {t["title"]: t for t in read_json("/api/tags").values()}
    assert tags["Scotland"]["parent"] == tags["Trips"]["id"]
    saved = [item for item in read_json("/api/items") if item["url"] == "https://example.org/ferry"]
    assert len(saved) == 1 and tags["Scotland"]["id"] in saved[0]["tags"]
    assert tags["Imported from browser"]["id"] in saved[0]["tags"]
    print(f"{phase} - account, secure cookies, search and nested bookmark tags verified")


def main():
    domain, phase = sys.argv[1:]
    owner, password = (sys.stdin.readline().strip() for _ in range(2))
    assert owner and len(password) >= 16 and owner != password
    base = f"https://{domain}"
    origin = base + ":14446"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")

        def route_request(route):
            url = urlparse(route.request.url)
            # Avoid third-party lookups for the built-in example links.
            if url.hostname != domain or url.path == "/content/fetch-image":
                return route.abort()
            return route.continue_()

        context.route("**/*", route_request)
        api = context.request
        for path in ("/", "/api/items", "/api/settings/user", "/api/setup/database", "/content/fetch-image"):
            response = api.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = context.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name="Open Faved", exact=True).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify_faved(context, page, password, phase)
        browser.close()


if __name__ == "__main__":
    main()
