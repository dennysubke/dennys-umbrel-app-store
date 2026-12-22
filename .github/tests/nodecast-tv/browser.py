"""Test a clean browser session through both login screens on each visit."""
import sys
import time
from urllib.parse import urljoin

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28389"
owner = sys.stdin.readline().strip()
password = sys.stdin.readline().strip()
provider = "http://web:18989"
first = phase == "install"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin)
    api = context.request
    for path in ("/", "/api/auth/setup-required", "/api/sources"):
        response = api.get(path, max_redirects=0, timeout=10000)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"]
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/api/version").json()["version"] == "2.2.8"
    assert api.get("/api/auth/setup-required").json()["setupRequired"] is first
    assert api.get("/api/sources").status == 401

    page = context.new_page()
    # Source setup and server-side HLS testing do not need external CDNs.
    page.route("https://cdn.jsdelivr.net/**", lambda route: route.abort())
    page.route("https://fonts.*.com/**", lambda route: route.abort())
    page.set_default_timeout(30000)
    page.goto("/", wait_until="domcontentloaded")
    expect(page.locator("#submit-btn")).to_have_text("Create Account" if first else "Sign In", timeout=25000)
    page.locator("#username").fill("Studio")
    page.locator("#password").fill(password)
    with page.expect_response("**/api/auth/" + ("setup" if first else "login")) as login:
        page.locator("#submit-btn").click()
    assert login.value.ok, login.value.status
    assert any(c["name"].startswith("nodecast_auth_") and c["secure"] and c["httpOnly"]
               for c in context.cookies())
    assert api.get("/api/auth/me").json()["role"] == "admin"
    print("Both logins and secure session passed on", phase)

    # The static navigation is visible before the asynchronous /auth/me
    # check has finished. The dashboard renders after handlers are bound.
    expect(page.locator("#home-content")).to_be_visible(timeout=30000)
    page.locator('.nav-link[data-page="settings"]').click()
    expect(page.locator("#tab-sources")).to_be_visible(timeout=15000)
    for kind, name, suffix in (("m3u", "Test channels", "/tv.m3u"), ("epg", "Test guide", "/guide.xml")):
        if first:
            page.locator("#add-" + kind).click()
            page.locator("#source-name").fill(name)
            page.locator("#source-url").fill(provider + suffix)
            with page.expect_response(lambda r: r.request.method == "POST" and r.url == origin + "/api/sources") as saved:
                page.locator("#modal-save").click()
            assert saved.value.status == 201
        expect(page.locator("#" + kind + "-list .source-name")).to_have_text(name, timeout=20000)
    sources = {s["type"]: s["id"] for s in api.get("/api/sources").json()}
    assert set(sources) == {"m3u", "epg"}
    for attempt in range(40):
        channels = api.get(f"/api/proxy/m3u/{sources['m3u']}").json()["channels"]
        guide = api.get(f"/api/proxy/epg/{sources['epg']}").json()["programmes"]
        if channels and guide:
            break
        time.sleep(0.5)
    assert channels[0]["name"] == "Studio One" and channels[0]["url"] == provider + "/sample.ts"
    assert guide[0]["title"] == "Morning Report" and guide[0]["channelId"] == channels[0]["epg_channel_id"]
    favorite = {"sourceId": sources["m3u"], "itemId": f"m3u_{sources['m3u']}_{channels[0]['id']}"}
    if first:
        assert api.post("/api/favorites", data=favorite, headers={"Origin": origin}).ok
    assert api.get("/api/favorites/check", params=favorite).json()["isFavorite"]
    print("M3U channel, XMLTV schedule and favorite passed on", phase)

    session = api.post("/api/transcode/session", headers={"Origin": origin}, data={
        "url": channels[0]["url"], "videoMode": "copy", "videoCodec": "h264"
    })
    assert session.ok, session.status
    stream = session.json()
    manifest = api.get(stream["playlistUrl"])
    assert manifest.ok and manifest.text().startswith("#EXTM3U")
    segment = next(line for line in manifest.text().splitlines() if line.endswith(".ts"))
    data = api.get(urljoin(stream["playlistUrl"], segment))
    assert data.ok and len(data.body()) >= 188 and data.body()[0] == 0x47
    assert api.delete("/api/transcode/" + stream["sessionId"], headers={"Origin": origin}).ok
    print("FFmpeg, HLS playlist and MPEG-TS segment passed on", phase)
    browser.close()
