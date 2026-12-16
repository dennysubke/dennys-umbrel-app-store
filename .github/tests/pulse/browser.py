"""Use the disposable Umbrel's HTTPS endpoint and a check local to Pulse."""
from pathlib import Path
import secrets
import sys

from playwright.sync_api import sync_playwright


origin = f"https://{sys.argv[1]}:7655"
first = sys.argv[2] == "install"
fixture = Path(sys.argv[3])
initial = sys.stdin.read().strip()
if first:
    (fixture / "changed").write_text("P1!" + secrets.token_urlsafe(24))
changed = (fixture / "changed").read_text()
targets = "/api/availability-targets"
check = {"name": "Pulse local test", "targetKind": "service", "address": "127.0.0.1",
         "protocol": "tcp", "port": 7655, "enabled": True}

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    page = browser.new_page(base_url=origin)
    page.set_default_timeout(30000)
    anon = pw.request.new_context(base_url=origin)
    assert anon.get("/api/health").ok
    for route in ["/api/state", targets]:
        assert anon.get(route).status in (401, 403)
    page.goto("/")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(initial if first else changed)
    with page.expect_response("**/api/login") as login:
        page.locator("#password").press("Enter")
    assert login.value.ok, login.value.status
    page.get_by_text("Connected", exact=True).first.wait_for()
    cookies = {c["name"]: c for c in page.context.cookies()}
    assert cookies["__Host-pulse_session"]["secure"] and cookies["__Host-pulse_session"]["httpOnly"]
    headers = {"X-CSRF-Token": cookies["pulse_csrf"]["value"], "Origin": origin}
    client = page.request
    assert client.get("/api/state").ok
    probe = client.post(targets + "/test", headers=headers, data=check)
    assert probe.ok and probe.json()["success"], probe.status
    if first:
        assert client.get(targets).json() == []
        saved = client.post(targets, headers=headers, data=check)
        assert saved.status == 201, saved.status
        (fixture / "check-id").write_text(saved.json()["id"])
    record, = client.get(targets).json()
    assert record["id"] == (fixture / "check-id").read_text()
    assert record["name"] == check["name"] and record["enabled"]
    page.goto("/availability")
    page.get_by_text(check["name"], exact=True).first.wait_for()
    if first:
        result = client.post("/api/security/change-password", headers=headers,
                             data={"currentPassword": initial, "newPassword": changed})
        assert result.ok, result.status
    else:
        previous = anon.post("/api/login", headers={"Origin": origin},
                             data={"username": "admin", "password": initial})
        assert previous.status == 401, previous.status
    browser.close()
    print(sys.argv[2], "verified live dashboard, login and local TCP check")
