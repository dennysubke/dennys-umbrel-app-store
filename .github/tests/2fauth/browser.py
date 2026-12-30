"""Exercise the browser against a new, disposable umbrelOS installation."""
import base64
import os
from pathlib import Path
import re
import secrets
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


def verify(page, phase, fixture):
    # Use a fresh browser session after restart, with no cookies from the first run.
    profile = fixture / "owner-password"
    email = "owner@example.org"
    if phase == "install":
        password = secrets.token_hex(18) + "Aa4!"
        profile.write_text(password)
        page.locator("#lnkRegister").click()
        page.locator("#txtName").fill("Test owner")
        action, endpoint = "#btnRegister", "/user"
    else:
        password = profile.read_text()
        action, endpoint = "#btnSignIn", "/user/login"
    page.locator("#emlEmail").fill(email)
    page.locator("#pwdPassword").fill(password)
    with page.expect_response(lambda r: r.request.method == "POST" and urlparse(r.url).path == endpoint) as auth:
        page.locator(action).click()
    assert auth.value.ok
    user = auth.value.json()
    assert user["is_admin"] and user["email_verification_satisfied"]
    assert not user["preferences"]["getOfficialIcons"]
    page.wait_for_url(re.compile(r"/(accounts|start)$"))

    # Disable further signups as recommended in the store description.
    page.goto("/admin/auth")
    expect(page.locator("#enforceStrongPasswords")).to_be_checked()
    signup = page.locator("#disableRegistration")
    if phase == "install":
        expect(signup).not_to_be_checked()
        with page.expect_response(lambda r: r.request.method in ("POST", "PUT") and "/api/v1/settings" in r.url) as saved:
            page.locator('label[for="disableRegistration"]').click()
        assert saved.value.ok
    expect(signup).to_be_checked()
    page.goto("/admin/app")
    expect(page.locator("#useEncryption")).to_be_checked()
    expect(page.locator("#checkForUpdate")).not_to_be_checked()

    if phase == "install":
        page.goto("/account/create")
        page.locator("#txtService").fill("Studio")
        page.locator("#txtAccount").fill("example")
        page.locator("#btnOtp_typetotp").click()
        page.locator("#txtSecret").fill(base64.b32encode(secrets.token_bytes(20)).decode())
        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/api/v1/twofaccounts")) as created:
            page.locator("#btnCreate").click()
        assert created.value.status == 201
    else:
        page.goto("/accounts")
    entry = page.locator(".tfa-cell").filter(has_text="Studio")
    expect(entry).to_have_count(1)
    expect(entry).to_contain_text("example")
    entry.click()
    modal = page.locator(".modal-otp.is-active")
    expect(modal).to_be_visible()
    modal.get_by_text(re.compile(r"^\d{3}\s?\d{3}$")).first.wait_for()
    if phase == "restart":
        profile.unlink()
    print("Verified administrator access, registration policy, encryption and TOTP display")


def main():
    domain, phase, folder = sys.argv[1:]
    if (os.getenv("GITHUB_ACTIONS") != "true" or phase not in ("install", "restart")
            or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain)):
        raise SystemExit(2)
    os.umask(0o077)
    owner = sys.stdin.readline().strip()
    base = "https://" + domain
    origin = base + ":8496"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US")
        api = ctx.request
        for path in ("/", "/register", "/api/v1/twofaccounts"):
            response = api.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify(page, phase, Path(folder))
        browser.close()


if __name__ == "__main__":
    main()
