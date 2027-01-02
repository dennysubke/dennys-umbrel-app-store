"""Verify local login and persistence of the recorder storage policy."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    marker = fixture / "recorder-user"
    new = phase == "install"
    page.goto("/")
    # Onboarding drops the label when it updates a field's value.
    username = page.get_by_test_id("text-field-input-username")
    if new:
        marker.write_text(secrets.token_hex(18))
        marker.chmod(0o600)
        page.get_by_label("Display Name", exact=True).fill("Harbour")
        # On first focus Viseron fills the username from the display name.
        username.click()
    else:
        username.fill("harbour")
    expect(username).to_have_value("harbour")
    page.get_by_label("Password", exact=True).fill(marker.read_text())
    if new:
        page.get_by_label("Confirm Password", exact=True).fill(marker.read_text())
    page.locator('button[type="submit"]').click()
    # Onboarding sets the session itself. Login may render briefly while
    # the cookie observer catches up; only Cameras signals completion.
    expect(page).to_have_title("Cameras | Viseron")
    page.goto("/#/settings/users")
    admin = page.get_by_role("button").filter(
        has=page.get_by_role("cell", name="harbour", exact=True)
    )
    expect(admin.get_by_role("cell", name="admin", exact=True)).to_be_visible()
    page.goto("/#/settings/configuration")
    lines = page.locator(".monaco-editor .view-lines").first
    expect(lines).to_contain_text("recorder")
    if new:
        # Edit only the shipped retention value. Preserve all other YAML.
        lines.locator(".view-line").filter(has_text="days: 7").click()
        page.keyboard.press("End")
        page.keyboard.press("Backspace")
        page.keyboard.type("3")
        expect(lines).to_contain_text("days: 3")
        save = page.get_by_role("button", name="Save", exact=True)
        save.click()
        expect(save).to_be_disabled()
        # The button is also disabled during the write. Wait for the
        # success callback to return focus to Monaco before stopping the app.
        expect(page.locator(".monaco-editor:focus-within")).to_be_visible()
    expect(lines).to_contain_text("days: 3")
    print(f"{phase}: recorder retention and admin verified")
