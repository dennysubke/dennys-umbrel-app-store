"""Install a private diary, log a play and check it again after restart."""
import sys

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
owner, admin = (sys.stdin.readline().strip() for _ in range(2))
base = f"https://{domain}"
origin = base + ":28432"
email = "alex@example.org"
expect.set_options(timeout=30000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    guest = pw.request.new_context(base_url=origin)
    for path in ("/", "/create-user", "/login", "/settings/server/general", "/api/v1/me",
                 "/users/Alex", "/webhooks/unknown/test"):
        response = guest.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    for player in ("jellyfin", "emby", "plex", "kodi"):
        response = guest.post(f"/webhooks/{player}/invalid", data={}, max_redirects=0)
        assert response.status == 404, (player, response.status)
    assert context.request.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Movary", exact=True).click()
    if phase == "install":
        page.wait_for_url(origin + "/create-user")
        for field, value in (("email", email), ("name", "Alex"), ("password", admin), ("repeatPassword", admin)):
            page.locator(f'input[name="{field}"]').fill(value)
        page.locator('form button[type="submit"]').click()
    else:
        page.locator("#email").fill(email)
        page.locator("#password").fill(admin)
        page.get_by_role("button", name="Sign in", exact=True).click()
    page.wait_for_url(origin + "/users/Alex")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.get_by_role("heading", name="Overview", exact=True)).to_be_visible()
    page.goto("/settings/server/general")
    expect(page.locator("input#applicationUrlInput")).to_have_value(origin)
    expect(page.locator("#tmdbApiKeyInput")).to_be_editable()
    timezone = page.locator("#applicationTimezoneSelect")
    if phase == "install":
        # Exercise the settings form with an inert placeholder in the disposable database.
        page.locator("#tmdbApiKeyInput").fill("0" * 32)
        timezone.select_option("Europe/Berlin")
        page.locator("#generalServerUpdateButton").click()
        expect(page.get_by_text("Update was successful")).to_be_visible()
        hook = page.evaluate("""async () => {
            const response = await fetchWithCsrf('/settings/kodi/webhook', {method: 'PUT'})
            return (await response.json()).url
        }""")
        assert hook.startswith(origin + "/webhooks/kodi/")
        event = {"title": "Harbour", "uniqueIds": {"tmdbId": 10001}}
        assert guest.post(hook, data=event, max_redirects=0).status == 200
        page.goto("/users/Alex/movies/2-lighthouse")
        page.locator("#watchlistButton").click()
        expect(page.locator("#watchlistButton")).to_contain_text("Remove from Watchlist")
    else:
        expect(timezone).to_have_value("Europe/Berlin")
        expect(page.locator("#tmdbApiKeyInput")).to_have_value("0" * 32)
    for path, title in (("history", "Harbour"), ("watchlist", "Lighthouse")):
        page.goto("/users/Alex/" + path)
        expect(page.locator(f'#moviePosterView img[alt="{title} Poster"]')).to_be_visible()
    guest.dispose()
    browser.close()
    print(phase, "Umbrel authentication, Movary settings, Kodi play and watchlist verified")
