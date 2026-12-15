from playwright.sync_api import expect, sync_playwright

import sys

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
    # Upstream accepts mainnet-style hashes only on single-block URLs.
    for path, heading in [("/missing", "Missing Transactions"), ("/conflicting", "Conflicting Transactions"),
                          ("/missing-sanctioned", "Sanctioned"), ("/faq", "FAQ")]:
        assert page.goto(path).ok
        expect(page.locator("body")).to_contain_text(heading)
        if path == "/conflicting":
            expect(page.locator("body")).to_contain_text(block_hash)
    assert api.get("/static/css/site.css").ok
    assert b"<rss" in api.get("/missing/feed.xml").body()
    print("Verified protected routes, login, template comparison, conflicts, FAQ and feed.")
    browser.close()
