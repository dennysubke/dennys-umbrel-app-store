"""Use only synthetic data and a fresh account on the temporary Umbrel."""
from pathlib import Path
import os
import sys
import secrets

from playwright.sync_api import sync_playwright

origin = f"https://{sys.argv[1]}:9095"
stage = sys.argv[2]
fixture = Path(os.environ["RUNNER_TEMP"]) / "linkding"
password = sys.stdin.read().strip()
first = stage == "install"
if first:
    (fixture / "changed").write_text(secrets.token_urlsafe(24))
changed = (fixture / "changed").read_text()
link = "https://example.org/reading"
snapshot = b"<!doctype html><title>Test</title><p>Saved on Umbrel</p>"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    page = browser.new_page(base_url=origin)
    page.set_default_timeout(15000)
    anon = pw.request.new_context(base_url=origin)
    assert anon.get("/api/bookmarks/").status in (401, 403)
    assert anon.get("/health").json() == {"version": "1.47.0", "status": "healthy"}
    page.goto("/")
    page.locator("input[name=username]").fill("admin")
    page.locator("input[name=password]").fill(password if first else changed)
    page.locator("input[type=submit]").click()
    page.wait_for_url(origin + "/bookmarks")
    cookies = {c["name"] for c in page.context.cookies() if c["secure"]}
    assert {"ld_sessionid", "ld_csrftoken"} <= cookies
    print("Verified HTTPS login and private access", stage, flush=True)

    page.goto("/settings/integrations")
    assert origin + "/bookmarks/new" in page.locator("#bookmarklet-server").get_attribute("href")
    if first:
        page.get_by_text("Create API token", exact=True).click()
        page.locator("#token-name").fill("Test browser")
        page.get_by_role("button", name="Create Token").click()
        token = page.locator("#new-token-key").input_value()
        assert token
        (fixture / "token").write_text(token)
    api = pw.request.new_context(base_url=origin, extra_http_headers={
        "Authorization": "Token " + (fixture / "token").read_text()
    })
    if first:
        result = api.post("/api/bookmarks/?disable_scraping&disable_html_snapshot", data={
            "url": link, "title": "Reading by the sea", "notes": "Bring a notebook",
            "tag_names": ["coast", "reading"], "unread": True
        })
        assert result.status == 201, result.status
        saved = api.post("/api/bookmarks/singlefile/", multipart={
            "url": link, "file": {"name": "page.html", "mimeType": "text/html", "buffer": snapshot}
        })
        assert saved.status == 201, saved.status

    result = api.get("/api/bookmarks/", params={"q": "#coast"})
    assert result.status == 200 and result.json()["count"] == 1
    bookmark = result.json()["results"][0]
    assert bookmark["url"] == link and bookmark["unread"] and not bookmark["shared"]
    assert bookmark["notes"] == "Bring a notebook"
    assets = f'/api/bookmarks/{bookmark["id"]}/assets/'
    saved = api.get(assets).json()["results"]
    assert len(saved) == 1
    url = assets + str(saved[0]["id"]) + "/download/"
    assert api.get(url).body() == snapshot
    assert anon.get(url).status in (401, 403)
    page.goto("/bookmarks?q=%23coast")
    page.locator(".bookmark-list").get_by_text("Reading by the sea", exact=True).wait_for()
    export = page.request.get("/settings/export").text()
    assert "NETSCAPE-Bookmark-file" in export and link in export and "coast" in export
    print("Verified token, bookmark, tag filter, note, snapshot and export", stage, flush=True)

    page.goto("/settings/general")
    assert bool(page.locator('[name=enable_automatic_html_snapshots]').count()) == (stage == "snapshots")
    if first:
        page.goto("/change-password/")
        for name, value in [("old_password", password), ("new_password1", changed), ("new_password2", changed)]:
            page.locator(f"input[name={name}]").fill(value)
        page.locator("input[type=submit]").click()
        page.wait_for_url(origin + "/password-change-done/")
    browser.close()
