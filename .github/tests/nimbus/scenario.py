"""Check initial setup and a private Nimbus board through the proxy."""
import secrets
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    new = phase == "install"
    marker = fixture / "nimbus-user"
    ident = fixture / "board-id"
    path = "/api/v1/boards"
    page.goto("/setup" if new else "/login")
    if new:
        marker.write_text(secrets.token_hex(18) + "Aa7!")
        marker.chmod(0o600)
        page.get_by_role("button", name="Get Started").click()
        page.locator("#name").fill("Harbour Admin")
        page.locator("#confirmPassword").fill(marker.read_text())
    page.locator("#email").fill("host@example.org")
    page.locator("#password").fill(marker.read_text())
    page.locator('form button[type="submit"]').click()
    page.wait_for_url("**/dashboard**")
    origin = "https://" + urlsplit(page.url).netloc
    if new:
        result = page.request.post(path, headers={"Origin": origin}, data={
            "name": "Harbour", "slug": "harbour", "is_shared": False,
        })
        assert result.ok, result.status
    result = page.request.get(path)
    assert result.ok, result.status
    matches = [b for b in result.json() if b["slug"] == "harbour"]
    assert len(matches) == 1 and matches[0]["name"] == "Harbour"
    assert matches[0]["is_shared"] is False and matches[0]["owned"]
    if new:
        ident.write_text(matches[0]["id"])
    assert matches[0]["id"] == ident.read_text()
    page.goto("/board/harbour")
    expect(page.locator("body")).to_contain_text("Harbour")
    assert page.url.endswith("/board/harbour")
    print(f"{phase}: private dashboard identity verified")
