"""Create an admin and a room on a disposable Umbrel. Verify both after restart."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    marker = fixture / "admin-test"
    new = phase == "install"
    if new:
        marker.write_text(secrets.token_hex(18))
        marker.chmod(0o600)
    room = "Harbour Night"
    page.goto("/")
    if not new:
        choice = page.get_by_text(room, exact=True).first
        login = page.get_by_placeholder("Username or email", exact=True)
        choice.or_(login.filter(visible=True)).first.wait_for()
        if choice.is_visible():
            choice.click()
    field = lambda label: page.get_by_placeholder(label, exact=True)
    field("Username or email").fill("host@example.org")
    field("Password").fill(marker.read_text())
    if new:
        field("Confirm password").fill(marker.read_text())
        field("Display name").fill("Harbour Host")
    page.get_by_role("button", name="Create Account" if new else "Sign In", exact=True).click()
    page.locator('a[aria-label="Account"]').click()
    create = page.get_by_role("button", name="Create Room", exact=True)
    expect(create).to_be_visible()
    entry = page.locator("a[data-room-id]").filter(has_text=room)
    if new:
        expect(entry).to_have_count(0)
        create.click()
        field("Room name").fill(room)
        page.locator("form").filter(has=field("Room name")).get_by_role("button", name="Create Room").click()
    expect(entry).to_be_visible()
    entry.click()
    expect(field("Room name")).to_have_value(room)
    print(f"{phase}: admin access and room verified")
