import sys

from playwright.sync_api import expect, sync_playwright

domain, block_hash = sys.argv[1:]
origin = f"https://{domain}:8349"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    ctx = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1280, "height": 800})
    api = ctx.request
    for path in ["/", "/template-and-block", "/missing", "/conflicting", "/missing/feed.xml"]:
        assert api.get(path, max_redirects=0).status == 302, path
    dashboard = f"https://{domain}"
    assert api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.readline().strip()},
                    headers={"Origin": dashboard}).ok

    page = ctx.new_page()
    assert page.goto("/").ok
    expect(page).to_have_title("miningpool.observer")
    page.get_by_role("link", name="Templates & Blocks", exact=True).first.click()
    expect(page.locator("body")).to_contain_text(block_hash)
    expect(page.locator("body")).to_contain_text("1 missing transaction")
    for path, heading in [("/missing", "Missing Transactions"), ("/conflicting", "Conflicting Transactions"),
                          ("/missing-sanctioned", "Sanctioned"), ("/faq", "No UTXO scan has finished yet"),
                          (f"/template-and-block/{block_hash}", "Feerate Distribution in Template and Block"),
                          (f"/conflicting/{block_hash}", "Conflicts between Template and Block")]:
        response = page.goto(path)
        assert response.ok, (path, response.status)
        if path.startswith("/template-and-block/"):
            expect(page.locator("#feerate-chart svg")).to_be_visible()
        expect(page.locator("body")).to_contain_text(heading)
        if path == "/conflicting":
            expect(page.locator("body")).to_contain_text(block_hash)
    assert api.get("/static/css/site.css").ok
    for path in ["/missing/feed.xml", "/template-and-block/sanctioned-feed.xml"]:
        response = api.get(path)
        assert response.ok and b"<rss" in response.body(), (path, response.status)
    print("Verified protected routes, login, template comparison, conflicts, fee chart, pending scan and feeds.")
    browser.close()
