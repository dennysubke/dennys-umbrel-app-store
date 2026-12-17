"""Measure over Umbrel's authenticated gateway and keep the result in Chromium across restarts."""
import json
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright

domain, phase, folder = sys.argv[1:]
dashboard = f"https://{domain}"
origin = dashboard + ":18487"
state = Path(folder) / "browser.json"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/api/v1/info", "/api/v1/ping", "/api/v1/download?bytes=1024", "/history"]:
        assert client.get(route, max_redirects=0).status == 302, route
    assert client.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read().strip()},
                       headers={"Origin": dashboard}).ok
    info = client.get("/api/v1/info").json()
    assert info["server"]["name"] == ("Office" if phase == "settings" else "Umbrel")
    assert info["defaults"]["preset"] == ("quick" if phase == "settings" else "standard")
    assert not any(info["compat"].values()) and client.get("/metrics").status == 404
    assert client.get("/api/v1/ping").status == 204
    size = 1024 * 1024
    download = client.get(f"/api/v1/download?bytes={size}")
    assert download.ok and "no-store" in download.headers["cache-control"]
    assert len(download.body()) == size
    upload = client.post("/api/v1/upload", data=download.body(), headers={"Content-Type": "application/octet-stream"})
    assert upload.ok and upload.json()["bytes"] == sum(upload.json()["buckets"]) == size
    print("Verified authentication, defaults, ping and byte counts after", phase)

    if phase == "install":
        page = context.new_page()
        page.goto("/")
        expect(page.get_by_test_id("settings-summary")).to_contain_text("Standard preset")
        # Limit the traffic generated on the local runner while exercising the real endpoints.
        network = context.new_cdp_session(page)
        network.send("Network.enable")
        network.send("Network.emulateNetworkConditions", {
            "offline": False, "latency": 6, "downloadThroughput": 12_000_000, "uploadThroughput": 8_000_000,
        })
        page.get_by_role("button", name="Start test").click()
        expect(page.get_by_test_id("result-bar")).to_contain_text("Saved to history", timeout=100_000)
        with page.expect_download() as save:
            page.get_by_role("button", name="Download JSON").click()
        exported = json.loads(save.value.path().read_text())
        result, = exported["results"]
        assert exported["format"] == "bitgauge.history" and result["status"] == "complete"
        assert result["idle"]["path"] == "websocket"
        for direction in ("download", "upload"):
            assert result[direction]["status"] == "measured" and result[direction]["bitsPerSecond"] > 0
        # Save only local web data. Every test starts with a new Umbrel session.
        saved = context.storage_state(indexed_db=True)
        state.write_text(json.dumps({"cookies": [], "origins": saved["origins"]}))
        print("Verified browser download, upload, WebSocket latency and JSON export")
    else:
        empty = context.new_page()
        empty.goto("/history")
        expect(empty.get_by_role("heading", name="No results yet")).to_be_visible()
        restored = browser.new_context(base_url=origin, locale="en-US", storage_state=state)
        restored.add_cookies(context.cookies())
        page = restored.new_page()
        page.goto("/history")
        expect(page.get_by_test_id("history-count")).to_contain_text("1 of 1 matching")
        page.get_by_test_id("history-row").first.locator('a[href*="/result/"]').click()
        expect(page.get_by_test_id("phase-chart-download")).to_be_visible()
        expect(page.get_by_test_id("phase-chart-upload")).to_be_visible()
        print("Verified per-browser result history after", phase)
    browser.close()
