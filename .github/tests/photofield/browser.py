"""Exercise a fresh Photofield install on the disposable Umbrel host."""

import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


def verify(page, phase, fixture):
    api = page.context.request

    def get(path):
        result = api.get("/api/" + path)
        assert result.ok, (path, result.status)
        return result.json()

    def files(query="", collection="all-photos"):
        path = f"collections/{collection}/files"
        if query:
            path += "?search=" + query
        return {item["file_name"]: item for item in get(path)["items"]}

    def wait_for_files(names, query=""):
        for _ in range(90):
            found = files(query)
            if set(found) == names and all(item.get("width") for item in found.values()):
                return found
            time.sleep(0.5)
        raise AssertionError((names, found))

    assert get("capabilities")["tags"]["supported"]
    assert get("collections/all-photos")["layout"] == "TIMELINE"
    page.goto("/collections/all-photos")
    expect(page.locator(".top-bar .title")).to_contain_text("All photos")
    if phase == "empty":
        assert not files()
        expect(page.get_by_text("No photos found", exact=True)).to_be_visible()
        # The two PNGs are bundled with the application, so no user media is needed.
        for name, icon in [("forest", "android-chrome-192x192"), ("lake", "maskable-512x512")]:
            result = api.get(f"/{icon}.png")
            assert result.ok and result.body().startswith(b"\x89PNG")
            (fixture / f"{name}.png").write_bytes(result.body())
        print("Verified a fresh install with no photo access")
        return

    if phase == "scan":
        page.get_by_text("Rescan photos", exact=True).click()
    originals = wait_for_files({"forest.png", "lake.png"})
    page.wait_for_function("() => window.__PHOTOFIELD__?.currentScene?.file_count === 2")
    expect(page.locator(".ol-layer canvas").first).to_be_visible()
    assert set(files(collection="trip")) == {"lake.png"}
    assert set(files("filename:forest")) == {"forest.png"}
    for name, item in originals.items():
        response = api.get(f"/api/files/{item['id']}/original/{name}")
        assert response.ok and response.body() == (fixture / name).read_bytes()
    if phase == "scan":
        assert api.post("/api/tags/fav/files", data={"op": "ADD", "file_id": originals["lake.png"]["id"]}).ok
    wait_for_files({"lake.png"}, "tag:fav")
    page.goto("/collections/all-photos?search=tag%3Afav")
    page.wait_for_function("() => window.__PHOTOFIELD__?.currentScene?.file_count === 1")
    print(phase, "verified timeline, folder, originals, filename search and favorite")


def main():
    domain, phase, tmp = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    owner = sys.stdin.readline().strip()
    base = "https://" + domain
    origin = base + ":18962"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US")
        ctx.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
        api = ctx.request
        for path in ("/", "/collections/all-photos", "/api/collections", "/api/files/1", "/mcp"):
            result = api.get(path, max_redirects=0)
            assert result.status in (301, 302, 303, 307, 308) and "/app-auth" in result.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify(page, phase, Path(tmp))
        browser.close()


if __name__ == "__main__":
    main()
