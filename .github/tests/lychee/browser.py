"""Check setup, asynchronous uploads and imports through the actual Umbrel proxy."""
import re
import sys
import time
from pathlib import Path
from urllib.parse import unquote

from playwright.sync_api import sync_playwright


domain, phase, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18959"
owner, password = sys.stdin.read().splitlines()
album_file = Path(fixture, "album")
photo_file = Path(fixture, "photo")


def api(route, **options):
    headers = {"Accept": "application/json", "Origin": origin, "X-Requested-With": "XMLHttpRequest"}
    if "multipart" not in options:
        headers["Content-Type"] = "application/json"
    for cookie in context.cookies(origin):
        if cookie["name"] == "XSRF-TOKEN":
            headers["X-XSRF-TOKEN"] = unquote(cookie["value"])
    result = context.request.fetch("/api/v2/" + route, method="POST" if options else "GET",
                                   headers=headers, max_redirects=0, **options)
    assert result.ok, (route.split("?")[0], result.status)
    return result


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/install/admin", "/api/v2/Albums", "/uploads/"]:
        redirect = client.get(route, max_redirects=0)
        assert redirect.status in (301, 302, 303, 307, 308) and "/app-auth" in redirect.headers["location"]
    assert client.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    assert page.goto("/" if phase == "install" else "/login", wait_until="domcontentloaded").ok
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if phase == "install":
        page.locator("#username").fill("curator")
        page.locator("#password").fill(password)
        page.locator("#password_confirmation").fill(password)
        page.locator('button[type="submit"]').click()
        page.get_by_text("Admin account has been created.").wait_for()
        assert page.goto("/login", wait_until="domcontentloaded").ok
        print("Created the Lychee administrator behind Umbrel HTTPS")
    # Let the login form finish its guest requests before Lychee rotates
    # the session and CSRF cookies. Exercise the same sign-in as a user.
    page.locator("form #username").fill("curator")
    page.locator("form #password").fill(password)
    page.wait_for_load_state("networkidle")
    with page.expect_response(lambda r: r.url.endswith("/api/v2/Auth::login")) as login:
        page.locator("form button").last.click()
    assert login.value.ok, login.value.status
    page.wait_for_url("**/gallery*", wait_until="networkidle")
    print("Signed in through the Lychee form after", phase)
    assert api("Auth::user").json()["may_administrate"]
    assert any(c["name"] == "denny_lychee_session" and c["secure"] for c in context.cookies(origin))
    if phase == "install":
        album = api("Album", data={"title": "Field notes", "parent_id": None}).text().strip('"')
        assert re.fullmatch(r"[a-zA-Z0-9_-]+", album)
        album_file.write_text(album)
        # Use a bundled public icon as a small disposable photo.
        icon = client.get("/img/apple-touch-icon-ipad.png")
        assert icon.ok and icon.body().startswith(b"\x89PNG")
        meta = api("Photo", multipart={
            "file": {"name": "sample.png", "mimeType": "image/png", "buffer": icon.body()},
            "file_name": "sample.png", "album_id": album, "uuid_name": "", "extension": "",
            "chunk_number": "1", "total_chunks": "1", "apply_watermark": "0",
        }).json()
        expected = meta["expected_id"]
        assert expected
        for _ in range(60):
            result = api(f"Photo::uploadStatus?photo_ids%5B%5D={expected}").json()[0]
            if result["status"] in ("failed", "completed"):
                break
            time.sleep(2)
        assert result["status"] == "completed" and result["photo_id"], result["status"]
        photo_file.write_text(result["photo_id"])
        print("Processed a photo using the queue worker")
    album = album_file.read_text()
    assert photo_file.read_text() in api(f"Album::photos?album_id={album}").text()
    assert page.goto("/gallery/" + album, wait_until="domcontentloaded").ok
    page.get_by_text("Field notes", exact=True).first.wait_for(state="visible", timeout=35000)
    page.wait_for_load_state("networkidle")
    if phase == "import":
        imported = api("Import", data={
            "directories": ["/import"], "album_id": album, "delete_imported": False,
            "import_via_symlink": False, "skip_duplicates": True, "resync_metadata": False,
            "delete_missing_photos": False, "delete_missing_albums": False,
        }).json()
        assert imported["status"] and imported["job_count"] > 0
        print("Submitted a server import from the selected folder")
    print("Verified account, album and uploaded photo after", phase)
    browser.close()
