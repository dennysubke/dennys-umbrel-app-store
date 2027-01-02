"""Register a local editor and verify a Markdown page across a restart."""
import secrets
from urllib.parse import urlsplit

from playwright.sync_api import expect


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
        page.locator('form:has(#password1) input[type=submit]').click()
        expect(page.locator("#password1")).to_have_count(0)
    page.goto("/-/login")
    page.locator("#email").fill(email)
    page.locator("#password").fill(marker.read_text())
    page.locator('form:has(#password) input[type=submit]').click()
    expect(page.locator("#password")).to_have_count(0)
    if new:
        page.goto("/Harbour/edit")
        editor = page.locator(".cm-content").first
        editor.click()
        page.keyboard.press("Control+a")
        page.keyboard.insert_text("## Pier schedule\n\nRead the **tide tables** before leaving.")
        expect(editor).to_contain_text("tide tables")
        page.locator("#save-page-btn").click()
        page.locator("#commit-message").fill("Add departure checklist")
        with page.expect_response(
            lambda r: r.request.method == "POST" and urlsplit(r.url).path == "/Harbour/save"
        ) as saving:
            page.locator('#saveform input[type="submit"]').click()
        response = saving.value
        assert response.status in (302, 303), f"Saving Harbour returned HTTP {response.status}"
        assert urlsplit(response.headers["location"]).path == "/Harbour"
        page.wait_for_url("**/Harbour", wait_until="domcontentloaded")
    else:
        page.goto("/Harbour", wait_until="domcontentloaded")
    expect(page.locator("h2").filter(has_text="Pier schedule").first).to_be_visible()
    expect(page.locator("strong").filter(has_text="tide tables").first).to_be_visible()
    print(f"{phase}: wiki login and formatted page verified")
