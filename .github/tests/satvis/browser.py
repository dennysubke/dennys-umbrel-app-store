"""Log in through the disposable Umbrel and load the packaged WebGL app."""
import sys
import re
from html import unescape
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit
from playwright.sync_api import sync_playwright, expect

domain, stage, folder = sys.argv[1:]
base = "https://" + domain
url = base + ":13045"
stamp = Path(folder) / "epoch"
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader", "--no-proxy-server"])
    context = browser.new_context(base_url=url, locale="en-US", viewport={"width": 900, "height": 520})
    api = context.request
    for route in ["/", "/api/groups.json", "/data/gp/weather.json", "/api/ion.txt"]:
        assert api.get(route, max_redirects=0).status in (302, 303, 307, 308, 401, 403), route
    assert api.post(base + "/trpc/user.login", data={"password": sys.stdin.read()},
                    headers={"Origin": base}).ok
    index = api.get("/api/groups.json").json()
    assert {"stations", "weather"} <= {g["name"] for g in index["groups"]}
    assert api.get("/data/gp/index.json").json() == index
    bookmarks = index["presets"]["default"]["featured"]
    sky = next(b["query"] for b in bookmarks if b["query"].get("scene") == "Sky")
    about = api.get("/about").text()
    links = re.findall(r'href="(/\?[^"]*)"', about)
    queries = [dict(parse_qsl(urlsplit(unescape(link)).query, keep_blank_values=True)) for link in links]
    assert sky["stars"] == "Tycho1K" and sky in queries
    assert api.get("/api/gp/stations.json").json()[0]["metadata"]["modelFile"] == "ISS-(ZARYA).glb"
    assert api.get("/data/models/ISS-(ZARYA).glb").body().startswith(b"glTF")
    assert api.get("/data/imagery/NaturalEarthII/5/20/12.webp").body()[:4] == b"RIFF"
    assert api.get("/api/ion.txt").text() == ""
    assert api.get("/api/status").status == 404
    assert api.get("/tables/satcat.gz").status == 404
    assert api.post("/api/refresh", headers={"Origin": url}).status in (403, 405)
    if stage == "restart":
        assert stamp.read_text() == index["updated"]
    else:
        stamp.write_text(index["updated"])
        page = context.new_page()
        page.goto("/?tags=&sats=ISS+%28ZARYA%29&gs=53.075,8.807,Bremen&time=2026-10-05T12:00Z",
                  wait_until="domcontentloaded")
        assert page.evaluate("window.isSecureContext")
        page.wait_for_function("""() => window.cc?.sats.activeSatellites.length === 1 &&
            !window.cc.sats.building && window.cc.viewer.scene.globe.tilesLoaded""", timeout=110000)
        page.evaluate("() => {window.cc.viewer.selectedEntity = window.cc.sats.activeSatellites[0].defaultEntity}")
        panel = page.locator(".entity-info-panel")
        expect(panel.locator(".head__name")).to_have_text("ISS (ZARYA)", timeout=30000)
        panel.get_by_role("tab", name=re.compile("Passes")).click()
        expect(panel.locator(".hero__label")).to_contain_text("Bremen", timeout=30000)
        expect(panel.locator("tbody tr").first).to_be_visible(timeout=30000)
    print("Verified HTTPS login, local orbits and assets after", stage)
    browser.close()
