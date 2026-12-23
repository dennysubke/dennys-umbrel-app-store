"""Exercise the initial login, a contact and an uploaded file through Umbrel HTTPS."""
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase, state = sys.argv[1:]
base = "https://" + domain
origin = base + ":28420"
guide = "/static/public/umbrel.html"
owner, password = [sys.stdin.readline().strip() for _ in range(2)]
attachment = b"Customer support ticket attachment\n"
expect.set_options(timeout=30000)


def verify(page):
    api = page.context.request
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.get_by_text("Ld1!", exact=True)).to_be_visible()
    assert api.get("/health").json()["data"] is True
    assert api.get("/api/v1/contacts").status == 401
    page.get_by_role("link", name="Continue to LibreDesk").click()
    page.locator("#email").fill("System")
    page.locator("#password").fill("Ld1!" + password)
    with page.expect_response("**/api/v1/auth/login") as login:
        page.locator('form button[type="submit"]').click()
    assert login.value.ok, login.value.status
    page.wait_for_url("**/inboxes/assigned")
    cookies = {c["name"]: c for c in page.context.cookies(origin)}
    assert cookies["libredesk_session"]["secure"] and cookies["libredesk_session"]["httpOnly"]
    assert cookies["csrf_token"]["secure"]
    me = api.get("/api/v1/agents/me").json()["data"]
    assert me["first_name"] == "System" and me["id"] > 0
    config = api.get("/api/v1/settings/general").json()["data"]
    assert config["app.root_url"] == origin
    assert config["app.favicon_url"] == origin + "/images/pwa-icon-192.png"
    headers = {"X-CSRFTOKEN": cookies["csrf_token"]["value"], "Origin": origin}
    email = "taylor@example.test"
    if phase == "install":
        saved = api.post("/api/v1/contacts", headers=headers, multipart={
            "first_name": "Taylor", "last_name": "Brooks", "email": email,
        })
        assert saved.ok, saved.status
        upload = api.post("/api/v1/media", headers=headers, multipart={
            "files": {"name": "ticket.txt", "mimeType": "text/plain", "buffer": attachment},
        })
        assert upload.ok, upload.status
        media = upload.json()["data"]
        assert media["store"] == "fs" and media["size"] == len(attachment)
        Path(state).write_text(media["uuid"])
    assert api.get("/uploads/" + Path(state).read_text()).body() == attachment
    page.goto("/contacts/", wait_until="domcontentloaded")
    expect(page.get_by_text(email, exact=True).first).to_be_visible()
    page.goto(guide, wait_until="domcontentloaded")
    page.wait_for_url("**/inboxes/assigned")
    print(phase, "Verified HTTPS, System login, workspace URL, contact and attachment")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    for path in (guide, "/", "/api/v1/contacts", "/api/v1/agents/me", "/health"):
        response = context.request.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.goto(guide, wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open LibreDesk").click()
        page.wait_for_url(origin + "/**")
    verify(page)
    browser.close()
