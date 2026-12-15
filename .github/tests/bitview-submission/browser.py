"""Exercise the real daemon, UI and Umbrel authentication on a throwaway regtest chain."""
import sys
import time
from playwright.sync_api import sync_playwright, expect

domain, expected, block_hash = sys.argv[1:]
origin = f"https://{domain}:3113"
dashboard = f"https://{domain}"
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1280, "height": 800})
    api = context.request
    for path in ["/", "/_umbrel/status", "/health", "/api/blocks/tip/height", "/_umbrel/widget"]:
        assert api.get(path, max_redirects=0).status == 302, path
    assert api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.readline().strip()},
                    headers={"Origin": dashboard}).ok
    for i in range(120):
        status = api.get("/_umbrel/status").json()
        assert status["network"] == "regtest"
        assert not any(key in str(status).lower() for key in ["password", "cookie", "authorization"])
        if i % 10 == 0:
            print(status)
        if status["ready"] and status["height"] == int(expected):
            break
        time.sleep(3)
    else:
        raise AssertionError(status)
    health = api.get("/health").json()
    assert health["status"] == "healthy" and health["indexed_height"] == int(expected), health
    assert api.get("/api/blocks/tip/height").text().strip() == expected
    assert api.get("/api/blocks/tip/hash").text().strip() == block_hash
    assert api.get("/api/block/" + block_hash).json()["height"] == int(expected)
    assert api.get("/api/mempool").json()["count"] == 0
    assert api.get("/api/series/count").json()["distinct"] > 100
    assert api.get("/api").ok
    assert api.get("/openapi.json").json()["paths"]["/api/blocks/tip/height"]
    for i in range(15):
        widget = api.get("/_umbrel/widget").json()
        if widget["items"][3]["text"].isdigit():
            break
        time.sleep(2)
    assert widget["refresh"] == "30s" and widget["type"] == "four-stats" and len(widget["items"]) == 4
    assert widget["items"][1]["text"] == expected and widget["items"][2]["text"] == "0", widget
    assert int(widget["items"][3]["text"]) > 100
    print("Verified local block hash, height, mempool, series, schema and widget", widget)
    page = context.new_page()
    page.on("pageerror", lambda error: print("Browser:", str(error)[:160]))
    for path in ["/", "/explorer/", "/studio/"]:
        assert page.goto(path, wait_until="domcontentloaded").ok
        assert "Bitview" in page.title(), page.title()
        expect(page.locator("body")).not_to_be_empty()
        if path == "/explorer/":
            expect(page.locator('input').first).to_be_visible(timeout=30000)
        if path == "/studio/":
            expect(page.get_by_text("Library", exact=True).first).to_be_visible(timeout=30000)
        print("Browser:", path, page.title())
    browser.close()
