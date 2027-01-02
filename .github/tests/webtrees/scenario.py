"""Exercise the setup wizard, SQLite persistence and administrator login."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    marker = fixture / "local-admin"
    user = "harbouradmin"
    name = "harbour"
    title = "Harbour Families"
    page.goto("/")
    if phase == "install":
        marker.write_text(secrets.token_hex(18))
        marker.chmod(0o600)

        def advance(step):
            page.locator(f'button[name="step"][value="{step}"]').click()

        advance(2)
        advance(3)
        page.locator("#dbtype-sqlite").check()
        advance(4)
        page.locator("#dbname").fill("webtrees")
        advance(5)
        page.locator("#wtname").fill("Local Historian")
        page.locator("#wtuser").fill(user)
        page.locator("#wtemail").fill("historian@example.org")
        page.locator("#wtpass").fill(marker.read_text())
        advance(6)
        page.wait_for_load_state("domcontentloaded")
        page.goto("/index.php?route=/admin/trees/create")
        page.locator("#title").fill(title)
        page.locator("#name").fill(name)
        page.locator('form:has(#title) button[type=submit]').click()
    else:
        page.goto("/login/harbour")
        page.locator("#username").fill(user)
        page.locator("#password").fill(marker.read_text())
        page.locator('form:has(#username) button[type=submit]').click()
        page.goto("/admin/trees/manage/harbour")
    expect(page.locator("body")).to_contain_text(title)
    from urllib.parse import unquote
    assert "/admin/trees/manage/harbour" in unquote(page.url)
    print(f"{phase}: administrator and family tree verified")
