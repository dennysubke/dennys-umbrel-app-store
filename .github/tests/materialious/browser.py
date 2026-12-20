"""Use a fresh Chromium profile for each visit through the Umbrel HTTPS gateway."""
import sys
from urllib.parse import quote

from playwright.sync_api import TimeoutError as BrowserTimeout
from playwright.sync_api import expect, sync_playwright


domain, stage = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18951"
owner_password, app_password = sys.stdin.read().splitlines()
initial = stage == "initial"
title = "Weekend watch"
expect.set_options(timeout=30000)


def check_external_playback(page):
    # YouTube may decline traffic from hosted runners. Report it separately
    # from the reproducible local account, access control and storage checks.
    try:
        page.goto("/watch/aqz-KE-bpKQ", wait_until="domcontentloaded")
        page.wait_for_function(
            """() => [...document.querySelectorAll('video')].some(
                v => v.currentTime > 1 && v.videoWidth > 0 && !v.paused
            )""", timeout=45000
        )
        print("YouTube playback advanced in the Materialious player")
    except BrowserTimeout:
        print("::notice::Live YouTube playback could not be confirmed on this runner.")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/api/config", "/api/user/me"]:
        response = client.get(route, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308, 401, 403), (route, response.status)
    assert client.post(base + "/trpc/user.login", data={"password": owner_password},
                       headers={"Origin": base}).ok
    config = client.get("/api/config").json()
    assert config["version"] == "1.19.14" and config["backend"] == "materialious"
    assert config["builtWithBackend"] and config["internalAuth"] and config["requireAuth"]
    assert config["registrationAllowed"] is initial and not config["allowAnyProxy"]
    assert not config["requireCompanion"]
    assert client.get("/api/user/playlists").status == 401
    target = "/api/proxy/" + quote("https://www.youtube.com/", safe="")
    assert client.get(target, max_redirects=0).status == 401

    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    expect(page.locator("#username")).to_be_visible()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    toggle = page.locator(".registration-toggle button")
    if initial:
        toggle.click()
        expect(page.locator("#password-login h3")).to_have_text("Create account")
    else:
        expect(toggle).to_be_disabled()
    page.locator("#username").fill("admin")
    page.locator("#password").fill(app_password)
    endpoint = "/api/user/create" if initial else "/api/user/login"
    # The upstream password worker can take a while on small CPUs.
    with page.expect_response(origin + endpoint, timeout=180000) as auth:
        page.locator("#password-login button[type=submit]").click()
    assert auth.value.status == 200, auth.value.status
    page.wait_for_url(origin + "/subscriptions", timeout=90000)
    assert page.evaluate("JSON.parse(localStorage.getItem('backendInUse'))") == "yt"
    assert page.evaluate("async () => (await fetch('/api/user/me')).ok")
    assert page.evaluate("async () => (await fetch('/api/admin/users')).ok")
    page.goto("/playlists", wait_until="domcontentloaded")
    if initial:
        page.locator("button.extra").filter(has_text="Create playlist").first.click()
        expect(page.locator("#playlist-provider")).to_have_value("materialious")
        page.locator("#create-playlist #title").fill(title)
        with page.expect_response(lambda r: r.url == origin + "/api/user/playlists"
                                  and r.request.method == "POST") as created:
            page.locator("#create-playlist button[type=submit]").click()
        assert created.value.status == 201
    expect(page.get_by_text(title, exact=True).first).to_be_visible()
    lists = page.evaluate("async () => (await fetch('/api/user/playlists')).json()")
    assert len(lists) == 1 and lists[0]["titleCipher"] and title not in str(lists)
    print("Verified local login and private playlist", stage)
    if not initial:
        check_external_playback(page)
    browser.close()
