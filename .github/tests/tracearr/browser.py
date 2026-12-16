"""Verify the actual Umbrel route and Tracearr owner workflow with a fresh browser."""
import sys

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
origin = f"https://{domain}:30293"
password, app_password, key = sys.stdin.read().split()
expect.set_options(timeout=30000)


def api(path, body=None):
    status, result = page.evaluate("""
        async ([path, body]) => {
            const response = await fetch('/api/v1/' + path, body === null ? {} : {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(body)
            })
            return [response.status, await response.json()]
        }""", [path, body])
    assert 200 <= status < 300, (path, status, result.get("message", "")[:120])
    return result


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for path in ["/", "/health", "/api/v1/setup/status"]:
        assert client.get(path, max_redirects=0).status == 302, path
    assert client.post(f"https://{domain}/trpc/user.login", data={"password": password},
                       headers={"Origin": f"https://{domain}"}).ok
    health = client.get("/health").json()
    assert health["status"] == "ok" and health["redis"] and health["db"]
    assert health["timescale"]["installed"] and health["timescale"]["hypertable"]
    print("Verified Umbrel login, TimescaleDB and Redis")
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext")
    assert api("setup/status")["needsSetup"] == (phase == "install")
    if phase == "install":
        page.locator("label[for=server-type-jellyfin]").click()
        page.get_by_role("button", name="Continue", exact=True).click()
        page.fill("#name", "Cinema Owner")
        page.fill("#username", "cinema")
        page.fill("#email", "cinema@example.com")
        page.fill("#password", app_password)
        page.locator("button[type=submit][form]").click()
        expect(page.get_by_role("button", name="Skip", exact=True)).to_be_visible()
        assert not api("setup/status")["needsSetup"]
        print("Created the Tracearr owner")
        api("auth/jellyfin/connect-api-key", {
            "serverUrl": "http://test-jellyfin:8096", "serverName": "Cinema", "apiKey": key
        })
        page.goto("/", wait_until="domcontentloaded")
    else:
        page.fill("#identifier", "cinema")
        page.fill("#password", app_password)
        page.locator("form button[type=submit]").click()
    expect(page.get_by_text("Today", exact=True).first).to_be_visible()
    servers = api("servers")["data"]
    assert len(servers) == 1 and servers[0]["type"] == "jellyfin"
    assert "todayPlays" in api("stats/dashboard")
    print("Verified the dashboard and Jellyfin connection")
    if phase == "install":
        assert api("backup/create", {})["filename"].endswith(".zip")
    assert len(api("backup/list")) > 0
    print("Verified a stored database backup")
    browser.close()
