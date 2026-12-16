import sys
import time

from playwright.sync_api import expect, sync_playwright


domain, block_hash = sys.argv[1:]
origin = f"https://{domain}:8795"
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    ctx = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1280, "height": 900})
    api = ctx.request
    for path in ["/", "/api/status", "/peers/api/peers", "/api/blocks/latest"]:
        assert api.get(path, max_redirects=0).status == 302, path
    dashboard = f"https://{domain}"
    assert api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.readline().strip()},
                    headers={"Origin": dashboard}).ok

    def get(path):
        result = api.get(path)
        assert result.ok, (path, result.status)
        return result.json()

    for attempt in range(45):
        latest = get("/api/blocks/latest")
        if latest and latest["hash"] == block_hash:
            break
        time.sleep(2)
    assert latest and latest["height"] == 2 and latest["hash"] == block_hash, latest
    health = get("/api/health")
    assert health["ok"] and health["allServicesOk"], health
    status = get("/api/status")
    assert status["blockHeight"] == 2 and not status["stratumRaceEnabled"], status
    assert not get("/api/rotation")["enabled"]
    widget = get("/api/widget/traffic")
    assert widget["type"] == "three-stats" and len(widget["items"]) == 3, widget
    assert get("/peers/world.json")
    assert "peers" in get("/peers/api/peers")
    page = ctx.new_page()
    assert page.goto("/").ok
    expect(page).to_have_title("Peer Lab")
    expect(page.locator("#block-height-number")).to_have_text("2", timeout=25000)
    # The first visit starts with every dashboard section collapsed.
    map_button = page.get_by_role("button", name="Map", exact=True)
    expect(map_button).to_be_visible()
    if map_button.get_attribute("aria-expanded") == "false":
        map_button.click()
    expect(page.locator("#map")).to_be_visible(timeout=15000)
    # Exercise a same-origin write without enabling pool or peer connections.
    response = page.evaluate("""async () => {
        const res = await fetch('/api/stratum/toggle', {
            method: 'POST', headers: {'Content-Type':'application/json'},
            body: JSON.stringify({enabled: false})
        })
        return await res.json()
    }""")
    assert response["ok"] and response["enabled"] is False, response
    print("Verified Umbrel login, map, peer API, block hash, traffic widget and optional features off.")
    browser.close()
