"""Use two independent browser sessions through Umbrel's HTTPS proxy."""
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28397"
owner = sys.stdin.readline().strip()
title = "Studio Lab"
rack = "Studio A"
first = phase == "install"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1520, "height": 850})
    api = context.request
    for path in ("/", "/config.js", "/api/health", "/api/layouts", "/api/assets/example"):
        r = api.get(path, max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/api/health").json()["ok"]
    version = api.get("/version.json").json()
    assert version["version"] == api.get("/api/version").json()["version"] == "26.12.2"
    assert 'storage: "server"' in api.get("/config.js").text()

    def find_layout():
        return next((v for v in api.get("/api/layouts").json()["layouts"]
                     if v["name"] == title and v["rackCount"] == 1 and v["valid"]), None)

    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    expect(page.get_by_test_id("sidebar-tab-layouts")).to_be_visible(timeout=30000)
    if first:
        page.get_by_role("button", name="Add a rack", exact=True).click()
        page.locator('[data-testid^="layout-tab-"]').first.dblclick()
        name = page.get_by_test_id("layout-name-input")
        name.fill(title)
        name.press("Enter")
        page.locator("#rack-name").fill(rack)
        page.locator("#rack-name").press("Enter")
        for _ in range(40):
            if find_layout():
                break
            time.sleep(0.5)
    else:
        page.get_by_test_id("sidebar-tab-layouts").click()
        page.locator('[data-testid^="layout-item-"]').filter(has_text=title).first.click()
    expect(page.locator(".rack-dual-view-name")).to_have_text(rack, timeout=15000)
    item = find_layout()
    assert item
    url = "/api/layouts/" + item["id"]
    saved = api.get(url)
    assert saved.ok and rack in saved.text() and saved.headers["x-rackula-updated-at"]
    print("Confirmed the rack and its YAML in the", phase, "session")

    # Use a second layout for the image and snapshot so UI autosave cannot
    # reconcile away an image that is absent from the open rack.
    key = "54c4be7f-d392-4361-adef-a00709697833"
    backup = "/api/layouts/" + key
    asset = "/api/assets/" + key + "/custom-router/front"
    image = api.get("/brand/logo-mark-256.png").body()
    assert image.startswith(b"\x89PNG")
    body = saved.text().replace(title, "Spare Lab").replace(item["id"], key)
    headers = {"Content-Type": "text/yaml", "Origin": origin}
    if first:
        assert api.put(backup, data=body, headers=headers).status == 201
        assert api.post(backup + "/snapshots", data=body, headers=headers).status == 201
        assert api.put(asset, data=image, headers={"Content-Type": "image/png", "Origin": origin}).ok
    assert rack in api.get(backup).text()
    assert api.get(asset).body() == image
    snapshots = api.get(backup + "/snapshots").json()["snapshots"]
    assert snapshots and rack in api.get(backup + "/snapshots/" + snapshots[0]["filename"]).text()
    if not first:
        assert api.delete(asset, headers={"Origin": origin}).ok
        assert api.delete(backup, headers={"Origin": origin}).ok
        assert api.get(backup).status == 404

    page.get_by_test_id("btn-command-palette").click()
    page.get_by_test_id("command-palette-item-export").click()
    page.get_by_test_id("select-export-format").select_option("pdf")
    with page.expect_download(timeout=30000) as export:
        page.get_by_test_id("btn-export-confirm").click()
    assert Path(export.value.path()).read_bytes().startswith(b"%PDF-")
    print("Verified snapshots, custom image, and PDF export")
    browser.close()
