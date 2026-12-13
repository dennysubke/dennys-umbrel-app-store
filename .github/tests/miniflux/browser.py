"""Check the real HTTPS login, API and persistent reading list without an external feed."""
import base64
import sys
from playwright.sync_api import expect, sync_playwright

origin = f"https://{sys.argv[1]}:8970"
install = sys.argv[2] == "install"
initial = sys.stdin.read()
changed = "disposable-miniflux-change-on-first-login"
username, password = ("admin", initial) if install else ("reader", changed)
title = "A coastal field guide"
opml = """<opml version="2.0" xmlns:miniflux="https://miniflux.app/opml">
  <head><title>Fixture</title></head><body><outline text="Travel">
    <outline type="rss" title="Field Notes" text="Field Notes" miniflux:disabled="true"
      xmlUrl="https://example.invalid/feed.xml" htmlUrl="https://example.invalid/"/>
  </outline></body></opml>"""


def auth(user, secret):
    encoded = base64.b64encode(f"{user}:{secret}".encode()).decode()
    return {"Authorization": f"Basic {encoded}"}


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    page = context.new_page()
    page.goto("/")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("#form-username").fill(username)
    page.locator("#form-password").fill(password)
    page.locator("#form-password").press("Enter")
    page.wait_for_url("**/unread")
    assert any(c["name"] == "MinifluxSessionID" and c["secure"] and c["httpOnly"]
               for c in context.cookies())

    assert context.request.get("/v1/me").status == 401
    api = pw.request.new_context(base_url=origin, extra_http_headers=auth(username, password))
    me = api.get("/v1/me").json()
    assert me["username"] == username and me["is_admin"]
    if install:
        assert api.post("/v1/import", data=opml, headers={"Content-Type": "application/xml"}).ok
    feed, = api.get("/v1/feeds").json()
    assert feed["title"] == "Field Notes" and feed["category"]["title"] == "Travel"
    assert "https://example.invalid/feed.xml" in api.get("/v1/export").text()
    if install:
        response = api.post(f"/v1/feeds/{feed['id']}/entries/import", data={
            "title": title, "url": "https://example.invalid/guide", "status": "unread",
            "content": "<p>Watch the tide from the old lighthouse.</p>",
        })
        assert response.ok
        entry_id = response.json()["id"]
        page.reload()
        page.get_by_text(title, exact=True).first.click()
        expect(page.get_by_text("Watch the tide from the old lighthouse.", exact=True)).to_be_visible()
        assert api.put(f"/v1/entries/{entry_id}/star").ok
        assert api.put(f"/v1/users/{me['id']}", data={"username": "reader", "password": changed}).ok
    else:
        assert context.request.get("/v1/me", headers=auth("admin", initial)).status == 401
        assert [user["username"] for user in api.get("/v1/users").json()] == ["reader"]
        item, = api.get("/v1/entries").json()["entries"]
        assert item["starred"] and item["status"] == "read"
        page.goto("/starred")
        expect(page.get_by_text(title, exact=True).first).to_be_visible()
    api.dispose()
    browser.close()
    print("Verified Miniflux", sys.argv[2])
