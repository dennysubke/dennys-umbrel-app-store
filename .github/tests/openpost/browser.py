"""Exercise first-run setup and recover a private draft and its media after restart."""
import base64
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

create = sys.argv[1] == "create"
email = "editor@example.org"
password = "Disposable-OpenPost-2026!"
workspace = "Community Studio"
title = "Community calendar draft"
text = "A photo for the community calendar."
image = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAGUlEQVR4nGPc7sPKQApgI"
    "kn1qIZRDUNKAwBbXwEobZNQWwAAAABJRU5ErkJggg=="
)

def checked(response):
    assert response.ok, (response.status, urlsplit(response.url).path, response.text()[:400])
    return response.json()

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--host-resolver-rules=MAP umbrel.local 127.0.0.1, MAP *.local 127.0.0.1"])
    context = browser.new_context(ignore_https_errors=True)
    context.set_default_timeout(45000)
    dashboard = context.new_page()
    dashboard.goto("https://umbrel.local/", wait_until="domcontentloaded")
    owner_password = dashboard.locator('input[type="password"]')
    owner_password.fill("disposable-openpost-host")
    owner_password.press("Enter")
    icon = dashboard.get_by_role("button").filter(has=dashboard.get_by_text("OpenPost", exact=True))
    with dashboard.expect_popup() as opened:
        icon.click()
    page = opened.value
    page.on("pageerror", lambda error: print("Browser error:", str(error).splitlines()[0][:180], flush=True))
    page.locator("#email").wait_for()
    location = urlsplit(page.url)
    assert location.scheme == "https" and location.port == 3467
    origin = f"{location.scheme}://{location.netloc}"
    api = origin + "/api/v1"
    if create and location.path != "/register":
        page.locator('a[href^="/register"]').first.click()
    if create:
        # Svelte may still show the login form while the registration route loads.
        page.wait_for_url("**/register**")
        page.locator("#confirmPassword").wait_for()
    page.locator("#email").fill(email)
    page.locator("#password").fill(password)
    if create:
        page.locator("#confirmPassword").fill(password)
    assert page.locator("form").filter(has=page.locator("#email")).evaluate("(form) => form.checkValidity()")
    action = "register" if create else "login"
    with page.expect_response(lambda r: r.request.method == "POST" and urlsplit(r.url).path == f"/api/v1/auth/{action}") as submitted:
        page.locator('form button[type="submit"]').click()
    auth = checked(submitted.value)
    assert auth["user"]["email"] == email
    session_cookie = submitted.value.header_value("set-cookie") or ""
    assert "httponly" in session_cookie.lower() and "secure" in session_cookie.lower()
    if create:
        page.locator("#workspace-name").fill(workspace)
        with page.expect_response(lambda r: r.request.method == "POST" and urlsplit(r.url).path == "/api/v1/workspaces") as created:
            page.locator('form button[type="submit"]').click()
        checked(created.value)

    request = context.request
    same_origin = {"Origin": origin, "Sec-Fetch-Site": "same-origin"}
    assert checked(request.get(api + "/auth/me"))["email"] == email
    workspace_id = next(item["id"] for item in checked(request.get(api + "/workspaces")) if item["name"] == workspace)
    if create:
        second = request.post(api + "/auth/register", headers=same_origin, data={"email": "second@example.org", "password": password})
        assert second.status == 403 and "registrations" in second.text().lower(), second.status
        media = checked(request.post(api + "/media/upload", headers=same_origin, multipart={
            "workspace_id": workspace_id, "file": {"name": "calendar.png", "mimeType": "image/png", "buffer": image}
        }))
        draft = checked(request.post(api + "/publications", headers=same_origin, data={
            "workspace_id": workspace_id, "title": title, "content_profile": "custom", "source_text": text,
            "media": [{"media_id": media["id"]}]
        }))
        assert draft["status"] == "draft"
    drafts = checked(request.get(api + "/publications", params={"workspace_id": workspace_id}))
    draft = next(item for item in drafts if item["title"] == title)
    assert draft["source_text"] == text and draft["status"] == "draft"
    asset_id = draft["media"][0]["id"]
    content = request.get(origin + "/media/" + asset_id)
    assert content.ok and content.body() == image
    anonymous = pw.request.new_context(ignore_https_errors=True)
    try:
        private = anonymous.get(origin + "/media/" + asset_id, max_redirects=0)
        assert private.status in (401, 403, 404), private.status
        # The admin and workspace API still sit behind Umbrel login.
        gated = anonymous.get(api + "/workspaces", max_redirects=0)
        assert gated.status in (302, 303, 307, 401, 403), gated.status
    finally:
        anonymous.dispose()
    page.close()
    with dashboard.expect_popup() as reopened:
        icon.click()
    reopened.value.wait_for_url(lambda url: urlsplit(url).port == 3467 and urlsplit(url).path not in ("/login", "/register", "/onboarding"))
    assert checked(context.request.get(api + "/auth/me"))["email"] == email
    browser.close()
    print("Verified OpenPost account, workspace, draft, private media and access policy.")
