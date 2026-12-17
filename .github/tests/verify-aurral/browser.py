"""Install through Umbrel HTTPS and play an indexed test track from a separate client."""
import sys
import time

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
owner, password = sys.stdin.read().splitlines()
dashboard = f"https://{domain}"
origin = f"{dashboard}:18986"
first = phase == "install"
username = "listener"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/api/health/bootstrap", "/api/onboarding/complete"]:
        assert client.get(route, max_redirects=0).status == 302, route
    assert client.post(dashboard + "/trpc/user.login", data={"password": owner},
                       headers={"Origin": dashboard}).ok
    status = client.get("/api/health/bootstrap").json()
    assert status["onboardingRequired"] == first and status["status"] == "ok"

    if first:
        page = context.new_page()
        page.goto("/", wait_until="domcontentloaded")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        page.locator("#onboarding-username").fill(username)
        page.locator("#onboarding-password").fill(password)
        page.locator("#onboarding-password-confirm").fill(password)
        go = page.get_by_role("button", name="Next", exact=True)
        go.click()
        expect(page.locator("#onboarding-download-folder")).to_have_value("/data", timeout=15000)
        page.locator("#onboarding-existing-music").fill("/music")
        page.get_by_role("button", name="Read in place").click()
        with page.expect_response("**/api/onboarding/complete") as setup:
            go.click()
        assert setup.value.ok and setup.value.json()["success"]
        page.close()

    login = client.post("/api/auth/login", headers={"Origin": origin},
                        data={"username": username, "password": password})
    assert login.ok and login.json()["user"]["role"] == "admin"
    auth = {"Authorization": "Bearer " + login.json()["token"]}
    info = client.get("/api/health/bootstrap", headers=auth).json()
    assert not info["onboardingRequired"] and info["rootFolderConfigured"]
    folders = client.get("/api/library/files/read-only-folders", headers=auth).json()["folders"]
    assert len(folders) == 1 and folders[0]["path"] == "/music" and folders[0]["readable"]

    player = pw.request.new_context(base_url=origin)
    fields = {"c": "umbrel-ci", "v": "1.16.1", "f": "json", "u": username}
    denied = player.post("/rest/ping.view", form={**fields, "p": "invalid"})
    assert denied.json()["subsonic-response"]["status"] == "failed"

    def request(method, **extra):
        return player.post(f"/rest/{method}.view", form={**fields, "p": password, **extra})

    assert request("ping").json()["subsonic-response"]["status"] == "ok"
    for _ in range(60):
        result = request("getRandomSongs").json()["subsonic-response"]
        songs = result["randomSongs"].get("song", [])
        if songs:
            break
        time.sleep(2)
    assert len(songs) == 1 and songs[0]["title"] == "Harbor Signal"
    stream = request("stream", id=songs[0]["id"], format="raw")
    assert stream.ok and stream.body().startswith(b"fLaC") and len(stream.body()) > 10000
    player.dispose()
    browser.close()
    print("Verified HTTPS login, library and Subsonic FLAC playback after", phase)
