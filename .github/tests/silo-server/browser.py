"""Check the Silo web app behind Umbrel HTTPS on a disposable test host."""

import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


def verify(page, origin, password, state, phase):
    api = page.context.request
    first = phase == "install"
    endpoint = "/api/v2/auth/setup" if first else "/api/v2/auth/login"
    status = api.get("/api/v2/system/setup")
    assert status.ok and status.json()["needs_setup"] == first
    if first:
        page.locator("input[autocomplete=username]").fill("Alex")
        page.locator("input[type=email]").fill("alex@example.invalid")
        field = "input[autocomplete=new-password]"
        page.locator(field).nth(0).fill(password)
        page.locator(field).nth(1).fill(password)
        with page.expect_response(lambda r: r.request.method == "POST"
                                  and urlparse(r.url).path == endpoint) as setup:
            page.locator("input[autocomplete=new-password]").nth(1).press("Enter")
        login = setup.value
    else:
        login = api.post(endpoint, data={"username": "Alex", "password": password},
                         headers={"Origin": origin})
    assert login.ok, login.status
    assert login.json()["user"]["role"] == "admin"
    auth = {"Authorization": "Bearer " + login.json()["access_token"], "Origin": origin}
    assert api.get("/api/v2/account/me", headers=auth).json()["username"] == "Alex"
    if first:
        assert not api.get("/api/v2/system/setup").json()["needs_setup"]
        print("Verified first administrator through the web interface")
        return

    if phase == "select":
        library = api.post("/api/v2/libraries", headers=auth, data={
            "name": "Movies", "type": "movies", "paths": ["/mnt/media"]
        })
        assert library.ok, library.status
        state.write_text(library.json()["id"])
        print("Created a movie library in the selected folder")
    library_id = state.read_text()
    libraries = api.get("/api/v2/libraries", headers=auth).json()["items"]
    assert any(item["id"] == library_id and item["paths"] == ["/mnt/media"] for item in libraries)
    for _ in range(60):
        items = api.get("/api/v2/admin/catalog/items", headers=auth).json()["items"]
        found = {(m["title"], v.get("codec_video")): m["content_id"]
                 for m in items if library_id in m["library_ids"] for v in m["versions"]}
        avc = found.get(("Harbour", "h264"))
        vp9 = found.get(("Lighthouse", "vp9"))
        if avc and vp9:
            print("Verified both H.264 and VP9 files in the catalog")
            if phase == "restart":
                supports_avc = page.evaluate("""() => Boolean(document.createElement('video')
                    .canPlayType('video/mp4; codecs="avc1.42E01E"'))""")
                print("Browser reports native H.264 playback:", supports_avc)
                check_player(page, password, avc if supports_avc else vp9)
            return
        time.sleep(2)
    raise AssertionError("Check movie scanning: " + str(sorted(found.keys())))


def check_player(page, password, content_id):
    page.locator("input[autocomplete=username]").fill("Alex")
    field = page.locator("input[autocomplete=current-password]")
    field.fill(password)
    field.press("Enter")
    page.get_by_role("link", name="Movies", exact=True).first.wait_for(state="attached")
    skip = page.get_by_text("Skip tour", exact=True)
    page.add_locator_handler(skip, lambda: skip.click())
    page.goto("/item/" + content_id, wait_until="domcontentloaded")
    with page.expect_response(lambda r: urlparse(r.url).path == "/api/v2/playback/start") as start:
        page.get_by_role("button", name="Play", exact=True).first.click()
    assert start.value.ok, start.value.status
    assert start.value.json()["outcome"] == "playable"
    print("Silo returned a playable plan")
    page.wait_for_function("""() => [...document.querySelectorAll('video')].some(
        v => v.readyState >= 2 && v.videoWidth > 0 && v.currentTime > 0.3 && !v.error)""")
    print("Verified playback through the Umbrel HTTPS proxy after restart")


def main():
    domain, phase, fixture = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    owner, initial = (sys.stdin.readline().strip() for _ in range(2))
    base = "https://" + domain
    origin = base + ":8498"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US")
        api = ctx.request
        redirect = api.get("/", max_redirects=0)
        assert redirect.status in (301, 302, 303, 307, 308) and "/app-auth" in redirect.headers["location"]
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify(page, origin, initial, Path(fixture) / "library-id", phase)
        browser.close()


if __name__ == "__main__":
    main()
