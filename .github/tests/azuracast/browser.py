"""Install a station via the UI and exercise it as an owner and a listener."""
import base64
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

domain, phase, folder = sys.argv[1:]
owner, password = sys.stdin.read().splitlines()
fixture = Path(folder)
first = phase == "install"
origin = f"https://{domain}:18495"
dashboard = f"https://{domain}"
tracks = [(220, "First Light", "North Pier"), (330, "Tidal Pool", "Harbor Club"),
          (440, "After Hours", "The Signal"), (550, "Night Ferry", "Alta Bay")]

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", color_scheme="dark",
                                  viewport={"width": 1444, "height": 684}, device_scale_factor=1.5)
    guest = browser.new_context(base_url=origin).request
    for url in ["/", "/setup", "/dashboard", "/api/status", "/api/admin/settings",
                "/public/northwave/dj", "/listen/northwave/radio.mp3", "/webdj/northwave/"]:
        assert guest.get(url, max_redirects=0).status in (302, 303, 307, 401, 403), url
    for url in ["/stream/other/radio.mp3", "/stream/northwave/admin/stats",
                "/stream/northwave/index.html", "/stream/northwave/"]:
        assert guest.get(url, max_redirects=0).status == 404, url
    assert guest.post("/stream/northwave/radio.mp3", max_redirects=0).status == 404
    if first:
        assert guest.get("/stream/northwave/radio.mp3", max_redirects=0).status == 404
    print("Access checks passed")
    api = context.request
    assert api.post(dashboard + "/trpc/user.login", data={"password": owner},
                    headers={"Origin": dashboard}).ok
    assert api.get("/api/status").json()["online"]
    page = context.new_page()
    page.set_default_timeout(45000)
    headers = {"Origin": origin}

    def remember_csrf(request):
        if request.url.startswith(origin + "/api/") and request.headers.get("x-api-csrf"):
            headers["X-API-CSRF"] = request.headers["x-api-csrf"]

    def capture(name):
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(1400)
        page.screenshot(path=fixture / "screens" / (name + ".png"), animations="disabled")

    page.on("request", remember_csrf)
    page.on("response", lambda r: print("HTTP", r.status, urlparse(r.url).path[:60])
            if r.status >= 400 and r.url.startswith(origin + "/api/") else None)
    page.goto("/" if first else "/login")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator('#login-form input[name="username"]').fill("studio@example.org")
    page.locator('#login-form input[name="password"]').fill(password)
    page.locator('#login-form button[type=submit]').click()
    if first:
        print("Creating the first radio station")
        page.locator("#edit_form_name").fill("Northwave")
        page.locator("#edit_form_description").fill("Independent music from the North Sea coast")
        page.locator("#edit_form_genre").fill("Electronic")
        page.get_by_role("tab", name="Streamers/DJs").click()
        page.locator("#edit_form_enable_streamers").check()
        with page.expect_response(lambda r: r.request.method == "POST" and
                                  "/api/admin/stations" in r.url) as station_created:
            page.get_by_role("button", name="Create and Continue").click()
        assert station_created.value.ok, station_created.value.status
        print("Saving the site URL and checking radio proxy defaults")
        page.locator("#edit_form_base_url").fill(origin)
        assert page.locator("#edit_form_use_radio_proxy").is_checked()
        page.get_by_role("button", name="Save and Continue").click()
    page.wait_for_url(re.compile(re.escape(origin) + r"/dashboard"))
    page.wait_for_load_state("load")
    page.get_by_text("Northwave", exact=True).first.wait_for()
    station = api.get("/api/station/northwave").json()
    assert station["name"] == "Northwave"
    stream = urlparse(station["listen_url"])
    assert stream.geturl().split("?")[0] == origin + "/listen/northwave/radio.mp3", stream
    prefix = f'/api/station/{station["id"]}'
    print("Station, HTTPS links and login verified after", phase)
    if first:
        assert "X-API-CSRF" in headers
        playlist = api.post(prefix + "/playlists", headers=headers, data={"name": "Coastal Sessions"})
        assert playlist.ok, playlist.status
        playlist_id = playlist.json()["id"]
        for freq, title, artist in tracks:
            audio = base64.b64encode((fixture / f"{freq}.mp3").read_bytes()).decode()
            result = api.post(prefix + "/files", headers=headers,
                              data={"path": title + ".mp3", "file": audio})
            assert result.ok, result.status
            song = result.json()["id"]
            update = api.put(f"{prefix}/file/{song}", headers=headers,
                             data={"title": title, "artist": artist, "playlists": [playlist_id]})
            assert update.ok, update.status
        print("Uploaded four MP3 files and assigned them to a playlist")
        # Creating a station does not put it on air. Use the same operation as
        # Start Station in the sidebar, only once, before the persistence check.
        started = api.post(prefix + "/restart", headers=headers, data={}, timeout=90000)
        assert started.ok and started.json()["success"], started.status
    for _ in range(35):
        state = api.get(prefix + "/status").json()
        if state.get("backendRunning") and state.get("frontendRunning"):
            break
        page.wait_for_timeout(2000)
    else:
        raise AssertionError("The station services did not start")
    print("Verified Icecast and Liquidsoap after", phase)
    files = api.get(prefix + "/files").json()
    assert {t[1] for t in tracks} <= {f["title"] for f in files}
    assert any(p["name"] == "Coastal Sessions" for p in api.get(prefix + "/playlists").json())
    if not first:
        # Wait for the first metadata update after a cold start.
        for _ in range(20):
            now = api.get("/api/nowplaying/northwave")
            if now.ok and now.json().get("is_online"):
                break
            page.wait_for_timeout(2000)
        page.reload()
        page.get_by_text("Northwave", exact=True).first.wait_for()
        capture("dashboard")
        page.goto(f'/station/{station["id"]}/files')
        page.get_by_text("First Light", exact=False).first.wait_for()
        capture("library")
        page.goto("/public/northwave")
        page.get_by_text("Northwave", exact=False).first.wait_for()
        capture("player")
    page.goto("/public/northwave/dj")
    page.locator("#dj_username").wait_for()
    assert page.evaluate("window.isSecureContext")
    if not first:
        decks = page.locator('input[type="file"]')
        for side in range(2):
            decks.nth(side).set_input_files([
                {"name": title + ".mp3", "mimeType": "audio/mpeg",
                 "buffer": (fixture / f"{freq}.mp3").read_bytes()}
                for freq, title, _ in tracks[side::2]
            ])
        capture("webdj")
    print("Verified station library, playlist and browser mixer")
    browser.close()
