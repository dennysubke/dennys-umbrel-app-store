"""Verify local login and persistence of the recorder storage policy."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    marker = fixture / "recorder-user"
    new = phase == "install"
    page.goto("/")
    if new:
        marker.write_text(secrets.token_hex(18))
        marker.chmod(0o600)
        page.get_by_label("Display Name", exact=True).fill("Harbour")
    page.get_by_label("Username", exact=True).fill("harbour")
    page.get_by_label("Password", exact=True).fill(marker.read_text())
    if new:
        page.get_by_label("Confirm Password", exact=True).fill(marker.read_text())
    page.locator('button[type="submit"]').click()
    # Cookie sync and lazy loading can both unmount the form before a redirect.
    if new:
        page.wait_for_function("['Cameras | Viseron','Login | Viseron'].includes(document.title)")
        if page.title() == "Login | Viseron":
            page.get_by_label("Username", exact=True).fill("harbour")
            page.get_by_label("Password", exact=True).fill(marker.read_text())
            page.locator('button[type="submit"]').click()
    expect(page).to_have_title("Cameras | Viseron")
    page.goto("/#/settings/users")
    expect(page.get_by_text("harbour", exact=True).first).to_be_visible()
    page.goto("/#/settings/configuration")
    lines = page.locator(".monaco-editor .view-lines").first
    expect(lines).to_contain_text("recorder")
    if new:
        lines.click()
        page.keyboard.press("Control+a")
        page.keyboard.insert_text("webserver:\n  auth: {}\nstorage:\n  recorder:\n    tiers:\n      - path: /\n        events:\n          max_age:\n            days: 3\n")
        save = page.get_by_role("button", name="Save", exact=True)
        save.click()
        expect(save).to_be_disabled()
    expect(lines).to_contain_text("days: 3")
    print(f"{phase}: recorder retention and admin verified")
