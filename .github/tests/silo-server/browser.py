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
        if any(movie["title"] == "Harbour" and library_id in movie["library_ids"]
               and any(v.get("codec_video") == "h264" for v in movie["versions"]) for movie in items):
            print("Verified scanned H.264 file in the catalog")
            return
        time.sleep(2)
    raise AssertionError("The sample movie was not indexed")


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
