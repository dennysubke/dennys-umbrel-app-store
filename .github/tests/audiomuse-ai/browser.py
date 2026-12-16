"""Drive the setup wizard, login and CPU analysis through Umbrel's HTTPS proxy."""
import sys
import time

from playwright.sync_api import expect, sync_playwright

domain, stage = sys.argv[1:]
owner, nav_password, admin_password = sys.stdin.read().splitlines()
origin = f"https://{domain}:18008"
dashboard = f"https://{domain}"
nav_url = "http://navidrome_server_1:4533"


def completed(api, task):
    for _ in range(240):
        result = api.get("/api/status/" + task)
        assert result.ok, result.status
        data = result.json()
        if data["state"] == "SUCCESS":
            return
        assert data["state"] in ("NEW", "RUNNING"), (data["state"], data["task_type_from_db"])
        time.sleep(2)
    raise TimeoutError("AudioMuse task did not finish")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for route in ["/", "/setup", "/api/servers"]:
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": owner},
                    headers={"Origin": dashboard}).ok
    assert api.get("/api/health").json()["status"] == "ok"
    page = context.new_page()
    page.set_default_timeout(60000)
    page.goto("/")
    if stage == "install":
        expect(page.locator("#ms-add-btn")).to_be_visible()
        assert api.get("/api/setup").json()["has_admin_user"]
        print("Setup wizard is protected by Umbrel and the administrator exists")
        page.locator("#ms-add-btn").click()
        page.locator("#ms-name").fill("Home library")
        page.locator("#ms-type").select_option("navidrome")
        page.locator("#ms-cred-url").fill(nav_url)
        page.locator("#ms-cred-user").fill("listener")
        page.locator("#ms-cred-password").fill(nav_password)
        page.locator("#ms-make-default").check()
        page.locator("#ms-test-btn").click()
        expect(page.locator("#ms-feedback")).to_contain_text("Connection OK")
        with page.expect_response(lambda r: r.url.endswith("/api/servers") and
                                  r.request.method == "POST", timeout=150000) as saved:
            page.locator("#ms-save-btn").click()
        assert saved.value.ok, saved.value.status
        print("Navidrome connection tested and saved")

    page.locator("#login-user").fill("admin")
    page.locator("#login-password").fill(admin_password)
    page.locator("#login-form button").click()
    expect(page.locator("#login-form")).to_have_count(0)
    assert any(c["name"] == "audiomuse_jwt" and c["httpOnly"] for c in context.cookies(origin))
    servers = api.get("/api/servers")
    assert nav_password not in servers.text()
    assert any(s["name"] == "Home library" and s["is_default"] and s["server_type"] == "navidrome"
               for s in servers.json()["servers"])
    print("App login and saved default server verified after", stage)
    if stage == "install":
        # Save server reloads the document immediately. Read the persisted
        # task from the authenticated registry after the redirect to login.
        sweep = servers.json().get("sweep_task")
        if sweep:
            completed(api, sweep["task_id"])
        page.goto("/analysis")
        albums = page.locator("#config-num_recent_albums")
        expect(albums).to_have_value("0")
        albums.fill("1")
        with page.expect_response("**/api/analysis/start") as analysis:
            page.locator("#start-analysis-btn").click()
        assert analysis.value.ok, analysis.value.status
        print("Waiting for CPU analysis of the generated test track")
        completed(api, analysis.value.json()["task_id"])
    summary = api.get("/api/dashboard/summary")
    assert summary.ok and "workers" in summary.json()
    browser.close()
