"""Verify actual Umbrel ingress, RSSHub's built-in local route and feed lifecycle."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

from playwright.sync_api import expect, sync_playwright

domain, stage, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:1200"
saved = Path(fixture) / "links"
headers = {"X-RSSHub": "1"}
expect.set_options(timeout=30000)


def manage(action, **data):
    response = owner.post("/manage/" + action, data=data, headers=headers)
    assert response.ok, (action, response.status)
    return response.json()


def check_links(tokens):
    assert len(set(tokens)) == 3
    for fmt, token in zip(("rss", "atom", "json"), tokens):
        assert re.fullmatch(r"[a-zA-Z0-9_-]{32}", token)
        path = "/feed/" + token
        response = reader.get(path, max_redirects=0)
        assert response.status == 200, (fmt, response.status)
        if fmt == "json":
            feed = response.json()
            assert "feed+json" in response.headers["content-type"]
            assert feed["feed_url"].endswith(path)
            assert len(feed["items"]) == 1
        else:
            assert fmt + "+xml" in response.headers["content-type"]
            xml = ET.fromstring(response.body())
            name = "item" if fmt == "rss" else "{*}entry"
            assert len(xml.findall(".//" + name)) == 1
            assert xml.find(".//{*}link[@rel='self']").get("href").endswith(path)
        assert reader.get(path + "?format=json", max_redirects=0).status == 404
        assert reader.get(path, headers={"If-None-Match": response.headers["etag"]}).status == 304
    print("Verified three formats, item limits, self links and conditional requests")


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US")
    owner = context.request
    reader = pw.request.new_context(base_url=origin)
    for scheme in ("http", "https"):
        for path in ["/", "/manage/routes", "/manage/feeds", "/test/1"]:
            r = reader.get(f"{scheme}://{domain}:1200{path}", headers=headers, max_redirects=0)
            assert r.status in (301, 302, 303, 307, 308, 401, 403), (scheme, path, r.status)
    assert reader.get("/feed/unknown", max_redirects=0).status == 404
    assert owner.post(base + "/trpc/user.login", data={"password": sys.stdin.read()},
                      headers={"Origin": base}).ok
    assert owner.get("/manage/feeds").status == 403
    assert owner.get("/test/1").ok
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    page.get_by_role("searchbox").fill("nasa")
    page.locator(".source").filter(has_text="Astronomy Picture").first.click()
    expect(page.locator("#route")).to_have_value("/nasa/apod")
    assert page.evaluate("window.isSecureContext && location.origin") == origin

    if stage == "initial":
        for bad in ["https://example.org/", "//example.org", "/unknown-source-xyz/foo", "/test/1?format=invalid"]:
            response = owner.post("/manage/save", data={"route": bad}, headers=headers)
            assert response.status == 400
        # The upstream test route is generated offline and needs no accounts.
        page.locator("#route").fill("/test/filter")
        page.locator("#keyword").fill("Filter Title1")
        page.locator("#preview").click()
        expect(page.locator(".story")).to_have_count(1)
        page.locator("#save").click()
        expect(page.locator(".entry")).to_have_count(1)
        context.grant_permissions(["clipboard-read", "clipboard-write"], origin=origin)
        page.locator("[data-copy]").click()
        expect(page.locator("#toast")).to_have_text("Subscription link copied.")
        link = page.evaluate("navigator.clipboard.readText()")
        assert link.startswith(origin + "/feed/")
        tokens = [link.split("/")[-1]]
        for fmt in ["atom", "json"]:
            item = manage("save", route=f"/test/1?format={fmt}&limit=1")
            tokens.append(item["token"])
            assert manage("save", route=item["route"])["token"] == item["token"]
        check_links(tokens)
        saved.write_text("\n".join(tokens))
    else:
        tokens = saved.read_text().splitlines()
        check_links(tokens)
        page.locator("nav #feeds").click()
        expect(page.locator(".entry")).to_have_count(3)
        for width in (320, 390, 1280):
            page.set_viewport_size({"width": width, "height": 840})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator(".entry").filter(has_text="Test filter").locator(".revoke").click()
        page.locator("#confirm").click()
        expect(page.locator(".entry")).to_have_count(2)
        assert reader.get("/feed/" + tokens[0], max_redirects=0).status == 404
        assert reader.get("/feed/" + tokens[1], max_redirects=0).ok
        print("Links survived restart. Revoking one link left the others valid.")
    browser.close()
