"""Exercise the published login path, account policy, and media across a real app restart."""
import base64
import ipaddress
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

secure = sys.argv[1] == "https"
lan_ip = next(ip for ip in subprocess.check_output(["hostname", "-I"], text=True).split()
              if ipaddress.ip_address(ip).version == 4 and not ipaddress.ip_address(ip).is_loopback)
origin = "https://localhost:4007" if secure else f"http://{lan_ip}:4007"
email = "editor@example.org"
password = "Disposable-editor-2026!"
media_path = Path(os.environ["RUNNER_TEMP"]) / "postiz-test-media-path"
png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a94kAAAAASUVORK5CYII=")
register = sys.argv[1] == "register"

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(ignore_https_errors=secure)
    page.set_default_timeout(60000)
    # Postiz renders the HTML form before React attaches the submit handler.
    # Its variable context is published in a useEffect after hydration.
    page.on("requestfailed", lambda request: print(
        "Request failed:", request.method, urlparse(request.url).path, request.failure, flush=True))
    page.on("pageerror", lambda error: print("Browser error:", str(error).splitlines()[0][:240], flush=True))
    page.goto(origin + "/auth/login", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext") == secure
    page.wait_for_function("() => typeof window.vars?.backendUrl === 'string'")
    backend, secured = page.evaluate("() => [window.vars.backendUrl, window.vars.isSecured]")
    assert urljoin(origin, backend) == origin + "/api", (origin, backend)
    assert secured == secure, (origin, secured)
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
    if secure:
        auth = next(c for c in page.context.cookies() if c["name"] == "auth")
        assert auth["secure"] and auth["httpOnly"]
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
