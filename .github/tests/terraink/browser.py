"""Exercise the installed app without sending CI search queries to public services."""
import io
import sys
import tarfile
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import expect, sync_playwright


def exercise(context, origin):
    api = context.request
    html = api.get("/").text()
    assert "googletagmanager" not in html and "%VITE_" not in html
    assert api.get("/places/reverse?lat=91&lon=0").status == 400
    assert api.get("/places/unknown").status == 404
    assert api.get("/start.mjs").status == 404
    assert api.get("/updates.json").json()[0]["version"] == "0.5.1"
    with tarfile.open(fileobj=io.BytesIO(api.get("/source.tar.gz").body()), mode="r:gz") as source:
        names = {path.split("/", 1)[-1] for path in source.getnames()}
        assert {"LICENSE", "UMBREL.md", "umbrel/start.mjs", "bun.lock", "src/main.tsx"} <= names
        assert not any(path.startswith("node_modules/") for path in names)

    errors, unexpected, searches, tiles = [], [], [], []
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))

    def respond(route):
        url = route.request.url
        if url.startswith(origin + "/places/search?"):
            searches.append(url)
            route.fulfill(json=[dict(place_id=1, display_name="Bremen, Germany",
                                     lat="53.07582", lon="8.80716",
                                     address=dict(city="Bremen", country="Germany", country_code="de"))])
        elif url.startswith(origin + "/places/reverse?"):
            q = parse_qs(urlsplit(url).query)
            lat, lon = float(q["lat"][0]), float(q["lon"][0])
            city = "Bremen" if lat > 53 else "Hanover"
            route.fulfill(json=dict(display_name=city + ", Germany", lat=lat, lon=lon,
                                    address=dict(city=city, country="Germany")))
        elif url.startswith("https://tiles.openfreemap.org/"):
            cors = {"Access-Control-Allow-Origin": "*"}
            if url.endswith(".pbf"):
                tiles.append(url)
                route.fulfill(body=b"", content_type="application/x-protobuf", headers=cors)
            else:
                route.fulfill(json={"tilejson": "3.0.0", "maxzoom": 14,
                                    "tiles": ["https://tiles.openfreemap.org/{z}/{x}/{y}.pbf"]}, headers=cors)
        elif url.startswith(origin + "/") or not url.startswith(("https:", "http:")):
            route.continue_()
        else:
            unexpected.append(url)
            route.abort()

    page.route("**/*", respond)
    page.set_default_timeout(60000)
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    button = lambda name: page.get_by_role("button", name=name, exact=True)
    field = page.get_by_role("dialog").get_by_role("textbox")
    field.fill("Bremen")
    page.wait_for_timeout(1350)
    assert not searches
    field.press("Enter")
    button("Bremen, Germany").click()
    button("OK").click()
    expect(page.get_by_role("region", name="Current settings")).to_contain_text("Bremen")
    expect(page.locator("canvas.maplibregl-canvas").first).to_be_visible()
    button("Theme").click()
    expect(page.get_by_text("Midnight Blue", exact=True).first).to_be_visible()
    page.wait_for_load_state("networkidle")
    expect(page.get_by_role("region", name="Current settings")).to_contain_text("53.0758", timeout=30000)
    button("Export poster").click()
    expect(button("PDF")).to_be_visible()
    expect(button("RSVG")).to_be_visible()
    with page.expect_download(timeout=120000) as download:
        button("PNG").click()
    png = download.value.path().read_bytes()
    assert png.startswith(b"\x89PNG\r\n\x1a\n") and len(png) > 10000
    assert "bremen" in download.value.suggested_filename.lower(), download.value.suggested_filename
    assert len(searches) == 1 and tiles and not errors and not unexpected, (errors, unexpected, searches, len(tiles))
    print("Verified local source, explicit search, map canvas, theme menu and PNG export with offline fixtures")


if __name__ == "__main__":
    dashboard = "https://" + sys.argv[1]
    origin = dashboard + ":17200"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        context = browser.new_context(base_url=origin, locale="en-US", service_workers="block",
                                      viewport={"width": 1436, "height": 680})
        api = context.request
        for path in ["/", "/source.tar.gz", "/places/search?q=Test"]:
            assert api.get(path, max_redirects=0).status == 302, path
        assert api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read().strip()},
                        headers={"Origin": dashboard}).ok
        exercise(context, origin)
        browser.close()
