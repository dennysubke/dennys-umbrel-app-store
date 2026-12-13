"""Exercise the browser and API through the same authenticated Umbrel HTTPS origin."""
import sys

from playwright.sync_api import expect, sync_playwright

dashboard = f"https://{sys.argv[1]}"
origin = f"{dashboard}:7576"
install = sys.argv[2] == "install"
password = sys.stdin.read()
name = "Loopback lab"
target = "127.0.0.1:5201"

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    api = context.request
    for path in ("/", "/public", "/api/speedtest/public/history"):
        assert api.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403), path
    assert api.post(dashboard + "/trpc/user.login",
                    data={"password": "disposable-netronome-host"},
                    headers={"Origin": dashboard}).ok
    assert api.get("/api/auth/status").json()["hasUsers"]
    assert api.get("/api/speedtest/history").status == 401
    page = context.new_page()
    page.goto("/")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("#username").fill("admin")
    page.locator("#password").fill(password)
    page.locator("#password").press("Enter")
    expect(page.get_by_text("Dashboard", exact=True).first).to_be_visible(timeout=30000)
    assert api.get("/api/version").json()["version"] == "v0.17.0"
    if install:
        def post(path, data):
            response = api.post(path, data=data, headers={"Origin": origin}, timeout=80000)
            assert response.ok, (path, response.status)
            return response.json()

        post("/api/iperf/servers", {"name": name, "host": "127.0.0.1", "port": 5201})
        options = {"useIperf": True, "serverHost": target, "serverName": name,
                   "enableDownload": True, "enableUpload": True}
        post("/api/schedules", {"interval": "1h", "enabled": False, "serverIds": [], "options": options})
        result = post("/api/speedtest", options)
        assert result["downloadSpeed"] > 0 and result["uploadSpeed"] > 0
        page.reload()
    expect(page.get_by_text(name, exact=True).first).to_be_visible(timeout=20000)
    assert api.get("/api/iperf/servers").json()[0]["name"] == name
    assert api.get("/api/schedules").json()[0]["options"]["serverHost"] == target
    assert api.get("/api/speedtest/history").json()["data"][0]["testType"] == "iperf3"
    assert api.get("/api/export/speedtests?format=json").json()[0]["server_name"] == name
    assert name in api.get("/api/export/speedtests?format=csv").text()
    browser.close()
    print("Verified HTTPS login, speed test history, schedules and exports", sys.argv[2])
