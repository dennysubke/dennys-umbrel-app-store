"""Use the Umbrel HTTPS gateway, then open a saved project in a fresh browser."""
import json
from pathlib import Path
import re
import sys
import time

from playwright.sync_api import sync_playwright


domain, phase, fixture = sys.argv[1:]
origin = f"https://{domain}:21884"
owner_password, app_password = sys.stdin.read().split()
account = {"username": "studio", "password": app_password}
record = Path(fixture) / "design.json"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 900})
    client = context.request
    for route in ["/", "/api/designs", "/api/health"]:
        reply = client.get(route, max_redirects=0)
        assert reply.status == 302 and "/app-auth" in reply.headers["location"], route
    assert client.post(f"https://{domain}/trpc/user.login", data={"password": owner_password},
                       headers={"Origin": f"https://{domain}"}).ok

    def request(method, route, data=None, status=200):
        reply = client.fetch(route, method=method, data=data, headers={"Origin": origin},
                             max_redirects=0, timeout=60000)
        assert reply.status == status, (method, route, reply.status)
        return reply

    for attempt in range(60):
        health = request("GET", "/api/health").json()
        if health["ok"] and health["templates"] >= 366:
            break
        time.sleep(2)
    else:
        raise AssertionError("Template sync did not finish")
    print("Verified HTTPS, Umbrel login and", health["templates"], "templates")

    if phase == "install":
        request("POST", "/api/auth/register", account, 201)
    else:
        request("POST", "/api/auth/login", account)
    session = next(c for c in context.cookies() if c["name"] == "canvix_session")
    assert session["secure"] and session["httpOnly"]
    user = request("GET", "/api/auth/me").json()["user"]
    assert user["username"] == account["username"]
    assert user["admin"] == (phase == "admin")
    request("GET", "/api/admin/overview", status=200 if user["admin"] else 403)

    max_mb, quota_mb = (64, 512) if phase == "admin" else (32, 256)
    library = request("GET", "/api/media/library").json()
    assert library["quotaBytes"] == quota_mb * 1024 * 1024
    too_large = {"mime": "image/png", "size": max_mb * 1024 * 1024 + 1}
    rejection = request("POST", "/api/media", too_large, 413).json()
    assert f"{max_mb} MB" in rejection["error"]
    print("Verified upload limit and account quota in MB", max_mb, quota_mb)

    if phase == "install":
        templates = request("GET", "/api/templates").json()
        poster = next(t for t in templates if t["slug"] == "coffee-brew")
        saved = request("POST", "/api/designs", poster, 201).json()
        assert saved["ownerId"] == user["id"]
        doc = "/api/designs/" + saved["id"]
        request("PUT", doc, {"name": "Saturday coffee"})
        logo = request("GET", "/canvix.svg").body()
        assert b"<svg" in logo
        # Upload and finalize a real PNG, then compare its bytes on every restart.
        page = context.new_page()
        page.goto("/", wait_until="domcontentloaded")
        page.get_by_role("button", name=re.compile("back to your designs|start designing", re.I)).first.click()
        page.get_by_label("Create a design").first.wait_for()
        png = page.screenshot(clip={"x": 0, "y": 0, "width": 180, "height": 120})
        (record.parent / "tile.png").write_bytes(png)
        page.close()
        upload = request("POST", "/api/media", {"mime": "image/png", "size": len(png), "name": "tile.png"}, 201)
        media = "/api/media/" + upload.json()["id"]
        request("PATCH", media + "?offset=0", png)
        request("PUT", media, {"expectedSize": len(png)})
        record.write_text(json.dumps({"design": saved["id"], "media": media}))
        request("POST", "/api/auth/logout", {})
        assert request("GET", doc).json()["readOnly"]
        request("PUT", doc, {"name": "Guest edit"}, 403)
        request("POST", "/api/auth/login", account)

    ids = json.loads(record.read_text())
    project = request("GET", "/api/designs/" + ids["design"]).json()
    assert project["name"] == "Saturday coffee" and not project["readOnly"]
    assert project["pages"][0]["elements"] and project["ownerId"] == user["id"]
    assert request("GET", ids["media"]).body() == (record.parent / "tile.png").read_bytes()
    page = context.new_page()
    assert page.goto("/design/" + ids["design"], wait_until="domcontentloaded").ok
    page.locator(".konvajs-content canvas").first.wait_for(timeout=60000)
    assert page.evaluate("window.isSecureContext")
    if phase == "restart":
        page.get_by_label("Download", exact=True).click()
        with page.expect_download(timeout=60000) as download:
            page.get_by_role("dialog").get_by_role("button", name="Download 1 PNG").click()
        assert download.value.path().read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        print("Verified PNG export after restart")
    browser.close()
    print("Verified saved design, editing rights, media and administrator state on", phase)
