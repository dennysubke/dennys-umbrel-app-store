"""Exercise Mathesar's installer and create a database on the isolated app network."""
import secrets
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    marker = fixture / "local-administrator"
    new = phase == "install"
    page.goto("/")
    if new:
        marker.write_text(secrets.token_hex(18) + "Aa7!")
        marker.chmod(0o600)
        page.locator('input[name="username"]').fill("localadmin")
        for name in ("password1", "password2"):
            page.locator(f'input[name="{name}"]').fill(marker.read_text())
        for name in ("usage_stats", "one_time_installation_confirmation"):
            page.locator(f'input[name="{name}"]').uncheck()
        page.locator('form:has(input[name=password1]) button[type=submit]').click()
        expect(page.locator('input[name=password1]')).to_have_count(0)
    if not new or page.locator('input[name=password]').is_visible():
        page.goto("/auth/login/")
        page.locator('input[name=username]').fill("localadmin")
        page.locator('input[name=password]').fill(marker.read_text())
        page.locator('form:has(input[name=password]) button[type=submit]').click()
        expect(page.locator('input[name=password]')).to_have_count(0)

    def rpc(method, **params):
        origin = "https://" + urlsplit(page.url).netloc
        csrf = next(c["value"] for c in page.context.cookies(origin) if c["name"] == "csrftoken")
        reply = page.request.post("/api/rpc/v0/", headers={"Origin": origin, "X-CSRFToken": csrf},
                                  data={"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
        assert reply.ok, reply.status
        assert "result" in reply.json(), method
        return reply.json()["result"]

    if new:
        created = rpc("databases.setup.create_new", database="harbour", sample_data=["library_management"])
        assert created["database"]["name"] == "harbour"
    dbs = rpc("databases.configured.list")
    db = next(row for row in dbs if row["name"] == "harbour")
    assert db["needs_upgrade_attention"] is False
    schemas = rpc("schemas.list", database_id=db["id"])
    assert any(s["name"] == "Library Management" for s in schemas)
    print(f"{phase}: database and library schema verified")
