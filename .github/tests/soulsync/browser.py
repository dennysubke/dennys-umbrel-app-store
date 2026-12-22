"""Install through the actual wizard, then play the same file after a fresh login."""
import sys

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28390"
owner, password = (sys.stdin.readline().strip() for _ in range(2))
audio = "/stream/library-audio?path=/app/Transfer/Signal.flac"
first = phase == "install"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ("/", "/player", "/api/settings", audio):
        response = api.get(path, max_redirects=0, timeout=10000)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/api/startup-status").json()["status"] == "ready"
    print("Umbrel login protects the manager, player, settings and audio on", phase)

    page = context.new_page()
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/")
               else route.abort())
    page.set_default_timeout(40000)
    if first:
        assert api.get("/api/setup/status").json()["setup_complete"] is False
        env = api.get("/api/onboarding/environment").json()
        assert env["docker"] and env["folders"]["library"] == "/app/Transfer"
        states = api.post("/api/onboarding/check-paths", data={"paths": env["folders"]},
                          headers={"Origin": origin}).json()["results"]
        assert set(states) == set(env["folders"])
        for key, check in states.items():
            assert check["state"] == "ok" and not check.get("unmapped") and not check.get("inside"), key
        print("All wizard folders are distinct, mounted and writable")
        page.goto("/", wait_until="domcontentloaded")
        wizard = page.locator("[data-onboarding-step]")
        wizard.get_by_role("button", name="Set up SoulSync").click()
        wizard.locator("#ob-name").fill("Studio")
        wizard.get_by_text("Usernames and passwords", exact=True).click()
        wizard.locator("#ob-password").fill(password)
        for step in ("account", "purpose", "server", "folders", "sources", "metadata", "library"):
            expect(wizard).to_have_attribute("data-onboarding-step", step, timeout=20000)
            if step == "server":
                wizard.get_by_text("No server", exact=True).click()
            if step == "folders":
                expect(wizard.locator('input[value="/app/Transfer"]')).to_be_visible(timeout=20000)
            if step == "sources":
                wizard.get_by_role("button", name="Remove HiFi", exact=True).click()
            button = wizard.get_by_role("button", name="Continue", exact=True)
            expect(button).to_be_enabled(timeout=20000)
            button.press("Enter")
        with page.expect_response("**/api/setup/complete", timeout=90000) as completed:
            wizard.get_by_role("button", name="Open SoulSync").click(timeout=60000)
        assert completed.value.ok
        expect(wizard).to_have_count(0, timeout=30000)
        print("Completed standalone music setup in Chromium with password login")
    else:
        assert api.get("/api/settings", max_redirects=0).status == 401
        result = api.post("/api/auth/login", data={"username": "Studio", "password": password},
                          headers={"Origin": origin})
        assert result.ok and result.json()["success"], result.status
        print("The original SoulSync account still works")
    assert api.get("/api/setup/status").json()["setup_complete"] is True
    settings = api.get("/api/settings").json()
    assert settings["active_media_server"] == "soulsync"
    assert settings["soulseek"]["transfer_path"] == "/app/Transfer"
    assert settings["security"]["require_login"]
    player = api.get("/player")
    assert player.ok and "text/html" in player.headers["content-type"]
    clip = api.get(audio, headers={"Range": "bytes=0-127"})
    assert clip.status == 206 and clip.headers["content-range"].startswith("bytes 0-127/")
    assert len(clip.body()) == 128 and clip.body().startswith(b"fLaC")
    print("Standalone settings, player and partial FLAC playback passed on", phase)
    browser.close()
