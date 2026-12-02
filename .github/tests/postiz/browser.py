"""Exercise dashboard launches, account policy, and media across a real app restart."""
import base64
import os
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

mode = sys.argv[1]
secure = mode != "http"
host = {"register": "umbrel.local", "login": "umbrel", "https": "127.0.0.1", "http": "umbrel.local"}[mode]
entry = f"http://{host}:4007"
origin = f"https://{host}:4007" if secure else entry
email = "editor@example.org"
password = "Disposable-editor-2026!"
media_path = Path(os.environ["RUNNER_TEMP"]) / "postiz-test-media-path"
png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a94kAAAAASUVORK5CYII=")
register = mode == "register"

def open_channel_picker(page):
    page.get_by_role("button", name="Add Channel", exact=True).click()
    page.get_by_text("Bluesky", exact=True).first.wait_for()

def open_from_dashboard(dashboard):
    icon = dashboard.get_by_role("button").filter(has=dashboard.get_by_text("Postiz", exact=True))
    with dashboard.expect_popup() as opened:
        icon.click()
        if urlparse(dashboard.url).scheme == "http":
            dashboard.get_by_role("button", name="Open over HTTPS", exact=True).click()
    return opened.value


def check_channel_popup(calendar):
    # This is the return URL used after adding a channel. It must still notify the
    # calendar and close its own popup even when the main tab came from Umbrel.
    calendar.evaluate("""() => {
        const callback = window.open('/launches?added=true', '_blank');
        window.channelCallback = callback;
        window.addEventListener('message', function receive(event) {
            if (event.origin === location.origin && event.source === callback && event.data?.success === true) {
                window.channelAdded = true;
                window.removeEventListener('message', receive);
            }
        });
    }""")
    calendar.wait_for_function("() => window.channelAdded && window.channelCallback.closed")


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    context = browser.new_context(ignore_https_errors=secure)
    context.set_default_timeout(60000)
    dashboard = None
    if mode in ("register", "login"):
        dashboard = context.new_page()
        scheme = "http" if register else "https"
        dashboard.goto(f"{scheme}://{host}/", wait_until="domcontentloaded")
        owner_password = dashboard.locator('input[type="password"]')
        owner_password.fill("disposable-postiz-host")
        owner_password.press("Enter")
        page = open_from_dashboard(dashboard)
    else:
        page = context.new_page()
        page.goto(entry + "/auth/login", wait_until="commit")

    page.on("requestfailed", lambda request: print(
        "Request failed:", request.method, urlparse(request.url).path, request.failure, flush=True))
    page.on("pageerror", lambda error: print("Browser error:", str(error).splitlines()[0][:240], flush=True))
    page.wait_for_url(origin + "/auth/login")
    assert page.evaluate("window.isSecureContext") == secure
    # Wait until React has hydrated the sign-in form.
    page.wait_for_function("() => typeof window.vars?.backendUrl === 'string'")
    backend, secured = page.evaluate("() => [window.vars.backendUrl, window.vars.isSecured]")
    assert urljoin(origin, backend) == origin + "/api", (origin, backend)
    assert secured == secure, (origin, secured)
    anonymous = page.request.get(origin + "/api/user/self", max_redirects=0)
    assert anonymous.status in (401, 403), anonymous.status
    if register:
        page.get_by_role("link", name="Sign Up", exact=True).click()
        page.locator('input[name="company"]').fill("Community Studio")
    page.locator('input[name="email"]').fill(email)
    page.locator('input[name="password"]').fill(password)
    action = "register" if register else "login"
    with page.expect_response(lambda response: response.url == origin + "/api/auth/" + action) as submitted:
        page.locator('button[type="submit"]').click()
    assert submitted.value.status == 200, (action, submitted.value.status)
    page.wait_for_url("**/launches**")
    page.get_by_text("No channels yet", exact=True).first.wait_for()
    assert urlparse(page.url)[:2] == urlparse(origin)[:2]
    auth = next(c for c in page.context.cookies(origin) if c["name"] == "auth")
    assert auth["secure"] == secure and auth["httpOnly"] == secure
    if secure:
        assert submitted.value.header_value("auth") is None

    if dashboard:
        # A returning user clicks the same icon with a Postiz session already set.
        page.close()
        page = open_from_dashboard(dashboard)
        page.wait_for_url(origin + "/launches**")
        open_channel_picker(page)
        assert page.evaluate("window.opener === null")
        if register:
            check_channel_popup(page)

    # Reopen the original HTTP bookmark with the existing account, then use the hydrated calendar.
    page.goto(entry + "/auth/login", wait_until="commit")
    page.wait_for_url(origin + "/launches**")
    page.reload(wait_until="domcontentloaded")
    open_channel_picker(page)
    if mode == "login":
        with browser.new_context(**playwright.devices["Pixel 7"], ignore_https_errors=True,
                                 storage_state=page.context.storage_state()) as mobile:
            phone = mobile.new_page()
            phone.set_default_timeout(60000)
            phone.goto(entry + "/auth/login", wait_until="commit")
            phone.wait_for_url(origin + "/launches**")
            open_channel_picker(phone)
    assert page.request.get(origin + "/api/auth/can-register").json() == {"register": False}
    if register:
        upload = page.request.post(origin + "/api/media/upload-simple", multipart={
            "file": {"name": "community.png", "mimeType": "image/png", "buffer": png}
        })
        assert upload.ok, (upload.status, upload.text()[:300])
        path = urlparse(upload.json()["path"]).path
        assert path.startswith("/uploads/"), path
        media_path.write_text(path)
    uploaded = page.request.get(origin + media_path.read_text())
    assert uploaded.ok and uploaded.body() == png
    browser.close()
    print(f"Passed {action}, account policy and media round trip through port 4007.")
