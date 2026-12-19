"""Test the browser, API and worker via the disposable Umbrel HTTPS gateway."""
import json
from pathlib import Path
import secrets
import sys
import time

from playwright.sync_api import expect, sync_playwright


domain, phase, folder = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:13046"
fixture = Path(folder)
fresh = phase == "install"
initial = json.loads((fixture / "details.json").read_text())["credentials"]["password"]
email = "admin@solidping.io"
changed = fixture / "rotated"
checks = "/api/v1/orgs/default/checks"
targets = {
    "http": {"url": "http://127.0.0.1:4000/api/mgmt/health"},
    "icmp": {"host": "127.0.0.1"},
}

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for route in ["/d/", "/api/v1/config", "/s/default/home"]:
        status = api.get(route, max_redirects=0).status
        assert status in (302, 303, 307, 308, 401, 403), (route, status)
    assert api.post(base + "/trpc/user.login", data={"password": sys.stdin.read()},
                    headers={"Origin": base}).ok
    assert api.get("/api/mgmt/health").json()["status"] == "ok"
    assert not api.get("/api/v1/auth/providers").json()["registrationEnabled"]
    assert not api.get("/api/v1/config").json()["acquisitionPrompt"]["enabled"]
    assert api.get(checks).status in (401, 403)

    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext")
    page.get_by_test_id("login-email").fill(email)
    page.get_by_test_id("login-password").fill(initial if fresh else changed.read_text())
    page.get_by_test_id("login-submit").click()
    if fresh:
        password = secrets.token_hex(18)
        changed.write_text(password)
        page.get_by_test_id("forced-password-new").fill(password)
        page.get_by_test_id("forced-password-confirm").fill(password)
        with page.expect_response("**/api/v1/auth/change-password") as response:
            page.get_by_test_id("forced-password-submit").click()
        assert response.value.ok
    page.wait_for_url("**/d/orgs/default")
    expect(page.get_by_role("link", name="Checks", exact=True).first).to_be_visible(timeout=30000)
    token = page.evaluate("localStorage.getItem('solidping_session_token')")
    assert token
    headers = {"Authorization": f"Bearer {token}"}

    def current():
        result = api.get(checks, headers=headers)
        assert result.ok, result.status
        return {item["type"]: item for item in result.json()["data"]}

    if fresh:
        assert not current(), "Unexpected preconfigured checks"
        for kind, config in targets.items():
            created = api.post(checks, headers=headers, data={
                "name": f"Local {kind.upper()}", "type": kind, "config": config, "period": "10s",
            })
            assert created.status == 201, (kind, created.status)
        previous = {}
    else:
        previous = json.loads((fixture / "checks.json").read_text())
        assert not api.post("/api/v1/auth/login", data={"email": email, "password": initial}).ok

    # A previous successful result must not make a stopped worker pass on restart.
    for _ in range(45):
        rows = current()
        if (rows.keys() == targets.keys() and
                all(x["status"] == "up" and x.get("lastResultAt") and
                    x["lastResultAt"] != previous.get(k, {}).get("lastResultAt") for k, x in rows.items())):
            break
        time.sleep(2)
    else:
        raise AssertionError({k: v["status"] for k, v in rows.items()})
    if fresh:
        (fixture / "checks.json").write_text(json.dumps(rows))
    else:
        assert all(rows[k]["uid"] == previous[k]["uid"] for k in targets)
    page.goto("/d/orgs/default/checks")
    for kind in targets:
        expect(page.get_by_text(f"Local {kind.upper()}", exact=True).first).to_be_visible(timeout=20000)
    print("Verified HTTPS login, local HTTP and unprivileged ping after", phase)
    browser.close()
