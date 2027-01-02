"""Register a local editor and verify a Markdown page across a restart."""
import secrets
from urllib.parse import urlsplit

from playwright.sync_api import expect


def submit(page, path, button, target=None):
    """Require a successful form redirect, without logging credentials."""
    with page.expect_response(
        lambda r: r.request.method == "POST" and urlsplit(r.url).path == path
    ) as submitted:
        button.click()
    response = submitted.value
    if response.status not in (302, 303):
        body = response.text()
        reasons = (
            "The CSRF token is missing", "The CSRF session token is missing",
            "The CSRF token has expired", "The CSRF token is invalid",
            "The CSRF tokens do not match", "The referrer header is missing",
            "The referrer does not match the host", "The page path is too deep",
            "Invalid email address or password", "Bad Request", "Forbidden",
        )
        reason = next((msg for msg in reasons if msg in body), "unexpected response")
        raise AssertionError(f"POST {path} returned HTTP {response.status} ({reason})")
    destination = urlsplit(response.headers["location"]).path
    if target is not None:
        assert destination == target, f"Unexpected redirect from {path}"


def verify(page, phase, fixture, version):
    marker = fixture / "wiki-admin"
    new = phase == "install"
    email = "editor@example.org"
    if new:
        marker.write_text(secrets.token_hex(18) + "A1!")
        marker.chmod(0o600)
        page.goto("/-/register")
        page.locator("#email").fill(email)
        page.locator("#password1").fill(marker.read_text())
        page.locator("#password2").fill(marker.read_text())
        page.locator("#name").fill("Local Editor")
        submit(page, "/-/register", page.locator('form:has(#password1) input[type=submit]'), "/-/login")
        page.wait_for_url("**/-/login")
    else:
        page.goto("/-/login")
    page.locator("#email").fill(email)
    page.locator("#password").fill(marker.read_text())
    submit(page, "/-/login", page.locator('form:has(#password) input[type=submit]'))
    expect(page.locator('a[href="/-/logout"]').first).to_be_attached()
    if new:
        page.goto("/Harbour?edit")
        editor = page.locator(".cm-content").first
        editor.click()
        page.keyboard.press("Control+a")
        page.keyboard.insert_text("## Pier schedule\n\nRead the **tide tables** before leaving.")
        expect(editor).to_contain_text("tide tables")
        page.locator("#save-page-btn").click()
        page.locator("#commit-message").fill("Add departure checklist")
        submit(page, "/Harbour/save", page.locator('#saveform input[type="submit"]'), "/Harbour")
        page.wait_for_url("**/Harbour", wait_until="domcontentloaded")
    else:
        page.goto("/Harbour", wait_until="domcontentloaded")
    expect(page.locator("h2").filter(has_text="Pier schedule").first).to_be_visible()
    expect(page.locator("strong").filter(has_text="tide tables").first).to_be_visible()
    page.goto("/Harbour/history")
    change = page.get_by_role("row").filter(has_text="Add departure checklist")
    expect(change).to_contain_text("Local Editor")
    print(f"{phase}: wiki login, formatted page and Git history verified")
