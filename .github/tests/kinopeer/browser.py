"""Check both services and an actual Kinopeer preference across browser sessions."""
import sys
import time

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28398"
owner = sys.stdin.readline().strip()
first = phase == "install"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 900})
    api = context.request
    for path in ("/", "/api/settings", "/prowlarr/status", "/qbt/api/v2/app/version"):
        r = api.get(path, max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/healthz").text() == "ok"

    settings = api.get("/api/settings").json()
    assert settings["prowlarr"]["serverKey"], "Missing Prowlarr key"
    assert settings["prowlarr"]["address"]["source"] == "env"
    assert settings["qbittorrent"]["address"]["source"] == "env"
    assert settings["auth"]["enabled"] is False
    for kind in ("errors", "usage"):
        assert not settings["telemetry"][kind]["on"]
    assert settings["tmdb"]["source"] == "shared"
    headers = {"X-Kinopeer": "1"}
    version = api.get("/qbt/api/v2/app/version", headers=headers)
    assert version.ok and version.text().strip().lstrip("v").startswith("5."), ("qBittorrent", version.status)
    assert api.get("/qbt/api/v2/torrents/info", headers=headers).json() == []
    status = api.get("/prowlarr/status")
    assert status.ok and status.json()["version"], ("Prowlarr", status.status)
    print("Connected to qBittorrent", version.text().strip(), "and Prowlarr", status.json()["version"])

    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    expect(page.locator(".ks-side-status-head")).to_contain_text("qBittorrent", timeout=35000)
    page.locator('nav a[href="/settings"]').click()
    start_paused = page.get_by_role("switch", name="Start paused", exact=True)
    expect(start_paused).to_have_attribute("aria-checked", "false" if first else "true", timeout=20000)
    if first:
        start_paused.click()
        for attempt in range(25):
            if (api.get("/api/settings").json()["downloads"] or {}).get("startPaused"):
                break
            time.sleep(0.4)
    assert api.get("/api/settings").json()["downloads"]["startPaused"]
    expect(start_paused).to_have_attribute("aria-checked", "true")
    page.set_viewport_size({"width": 390, "height": 844})
    expect(page.locator('nav a[href="/"]')).to_be_visible(timeout=10000)
    print("Verified protected APIs, mobile navigation and Start paused on", phase)
    browser.close()
