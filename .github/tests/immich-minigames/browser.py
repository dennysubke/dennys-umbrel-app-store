"""Check both login gates, Immich v3 queries, image bytes, scores and restart."""
from pathlib import Path
import sys
import time

from playwright.sync_api import expect, sync_playwright

domain, stage, folder = sys.argv[1:]
dashboard = "https://" + domain
url = dashboard + ":22831"
password, initial = sys.stdin.read().splitlines()
history = Path(folder) / "game-id"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=url, locale="en-US")
    api = context.request
    for route in ["/", "/api/v1/health", "/api/v1/auth/me"]:
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": password},
                    headers={"Origin": dashboard}).ok
    assert api.get("/api/v1/health").json()["status"] == "ok"
    page = context.new_page()
    page.goto("/")
    if stage == "setup":
        expect(page.get_by_role("heading", name="Connect Immich")).to_be_visible()
        assert api.get("/api/v1/auth/me").status == 503
        print("Fresh install has setup instructions and blocks game access")
        browser.close()
        sys.exit(0)

    assert api.get("/api/v1/auth/me").status == 401
    page.locator("#email").fill("admin@example.com")
    page.locator("#password").fill(initial)
    page.locator("button[type=submit]").click()
    expect(page.get_by_text("More or Less", exact=True).first).to_be_visible(timeout=20000)
    assert api.get("/api/v1/auth/me").json()["is_admin"]
    assert any(c["name"] == "access_token" and c["secure"] and c["httpOnly"]
               for c in context.cookies(url))
    assert api.get("/api/v1/persons/search?query=Sam").ok
    assert api.get("/api/v1/albums/search?query=Summer").json()["results"][0]["name"] == "Summer walks"
    if stage == "play":
        for _ in range(60):
            result = api.post("/api/v1/games", data={"type": "dateguessr", "mode": "daysToDate"})
            if result.status == 201:
                break
            time.sleep(2)
        assert result.status == 201, result.status
        game = result.json()
        current = game["rounds"][0]
        # A cached preview used to leave the resumed round on its loading screen.
        for _ in range(2):
            page.goto("/dateguessr/daysToDate")
            page.get_by_role("button", name="Continue").first.click(timeout=20000)
            expect(page.locator("img[src*='/api/v1/assets/']").first).to_be_visible(timeout=20000)
        for _ in range(5):
            preview = api.get("/api/v1/assets/" + current["asset_ids"][0] + "/thumbnail")
            assert preview.ok and preview.headers["content-type"].startswith("image/") and preview.body()
            assert "no-store" in preview.headers["cache-control"]
            response = api.post(f"/api/v1/games/{game['id']}/rounds/{current['id']}",
                                data={"date": "2016-06-10"})
            assert response.ok, response.status
            answer = response.json()
            assert answer["answered_round"]["actual_date"]
            current = answer["next_round"]
        assert answer["finished"]
        history.write_text(game["id"])
    saved = api.get("/api/v1/games/" + history.read_text()).json()
    assert saved["finished"] and len(saved["rounds"]) == 5
    print("Verified HTTPS login, people, albums and completed game after", stage)
    browser.close()
