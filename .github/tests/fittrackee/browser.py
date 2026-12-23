"""Use only synthetic activity data on disposable umbrelOS hosts."""

import json
import sys
import time
from io import BytesIO
from urllib.parse import urlparse
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28428"
owner, initial, changed = [sys.stdin.readline().strip() for _ in range(3)]
email = "owner@fittrackee.invalid"
updated = "runner@example.invalid"
title = "Morning run by the river"
expect.set_options(timeout=30000)


def enter(page, api):
    for path in ("/", "/api/check-db", "/api/config", "/api/workouts"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open FitTrackee", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin


def verify(page, api):
    def get(path):
        result = api.get("/api/" + path)
        assert result.ok, (path, result.status)
        return result.json()

    def change(path, payload):
        csrf = next(c["value"] for c in page.context.cookies() if c["name"] == "csrf_access_token")
        result = api.post("/api/" + path, data=payload, headers={"X-CSRF-TOKEN": csrf})
        assert result.ok, (path, result.status)
        return result.json()

    assert get("check-db")["status"] == "success"
    config = get("config")["data"]
    assert config["version"] == "1.4.0" and config["enable_heatmap"]
    assert not config["is_registration_enabled"] and config["max_users"] == 1
    assert api.post("/api/auth/register", data={}).status == 403
    assert api.get("/api/auth/profile").status == 401
    page.locator("#email").fill(email if phase == "install" else updated)
    page.locator("#password").fill(initial if phase == "install" else changed)
    page.locator('#user-auth-form button[type=submit]').click()
    expect(page.locator("#dashboard")).to_be_visible()
    assert any(c["name"] == "access_token_cookie" and c["secure"] and c["httpOnly"]
               for c in page.context.cookies())
    profile = get("auth/profile")["data"]
    assert profile["role"] == "owner" and profile["is_active"]
    print(phase, "verified owner sign-in, secure cookies and closed registration")

    if phase == "install":
        assert not profile["nb_workouts"]
        assert not profile["accepted_privacy_policy"]
        # The pending privacy review must survive a hard reload. Only the
        # disposable account clicks through the review in this test.
        page.reload()
        page.locator(".policy-link").click()
        page.locator("#accepted_policy").check()
        page.locator('#user-privacy-policy button[type=submit]').click()
        page.wait_for_url(origin + "/profile")
        assert get("auth/profile")["data"]["accepted_privacy_policy"]
        page.goto("/profile/edit/account")
        expect(page.locator("#email")).to_have_value(email)
        page.wait_for_load_state("networkidle")
        page.locator("#email").fill(updated)
        page.locator("#password-field").fill(initial)
        page.locator("#new-password-field").fill(changed)
        page.locator('#user-account-edition button[type=submit]').click()
        expect(page.locator("#user-account-edition .success-message")).to_be_visible()
        record, = change("workouts/no_gpx", {
            "sport_id": 5, "title": title, "workout_date": "2026-04-04 08:15",
            "distance": 7.25, "duration": 2300, "ascent": 50, "descent": 50,
        })["data"]["workouts"]
        assert record["workout_visibility"] == "private"
        change("auth/account/export/request", {})
    else:
        assert api.post("/api/auth/login", data={"email": email, "password": initial}).status == 401

    assert get("auth/profile")["data"]["email"] == updated
    workouts = get("workouts")["data"]["workouts"]
    if phase == "restart":
        assert len(workouts) == 2 and profile["accepted_privacy_policy"]
        route, = [w for w in workouts if w["title"] == "Test route"]
        gpx = api.get("/api/workouts/" + route["id"] + "/original/download")
        assert gpx.ok and b"<name>Test route</name>" in gpx.body()
        assert get("workouts/heatmap?zoom=15")["data"]["cells"]
        print("GPX file and heatmap survived restart")
    workout, = [w for w in workouts if w["title"] == title]
    assert workout["distance"] == 7.25 and workout["title"] == title
    for _ in range(60):
        task = get("auth/account/export")["request"]
        if task["status"] not in ("queued", "in_progress"):
            break
        time.sleep(1)
    assert task["status"] == "successful"
    download = api.get("/api/auth/account/export/" + task["file_name"])
    assert download.ok
    with ZipFile(BytesIO(download.body())) as archive:
        assert archive.testzip() is None
        entry, = json.loads(archive.read("user_workouts_data.json"))
        assert entry["title"] == title and entry["distance"] == 7.25
    print(phase, "checked private run and downloaded background export")
    page.goto("/workouts/" + workout["id"])
    expect(page.locator("#workout")).to_contain_text(title)
    page.set_viewport_size({"width": 393, "height": 852})
    page.goto("/")
    expect(page.locator("#dashboard .mobile-menu")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print(phase, "verified workout details and mobile dashboard")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", timezone_id="Europe/Berlin")
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    page = context.new_page()
    enter(page, context.request)
    verify(page, context.request)
    browser.close()
