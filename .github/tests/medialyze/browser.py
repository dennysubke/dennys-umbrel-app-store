"""Test a new MediaLyze installation through Umbrel's HTTPS proxy."""

import os
import re
import secrets
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


def verify(page, origin, phase, fixture):
    api = page.context.request
    page.goto("about:blank")

    def get(endpoint):
        response = api.get("/api/" + endpoint)
        assert response.ok, (endpoint, response.status)
        return response.json()

    def post(endpoint, data):
        headers = {"Origin": origin, "X-CSRF-Token": get("auth/status")["csrf"]}
        response = api.post("/api/" + endpoint, data=data, headers=headers)
        assert response.ok, (endpoint, response.status)
        return response.json()

    status = get("auth/status")
    assert status["setup_required"] == (phase == "empty")
    assert not status["guest_enabled"] and status["identity"] is None
    password = fixture / "owner"
    if phase == "empty":
        password.write_text(secrets.token_hex(24))
    post("auth/setup" if phase == "empty" else "auth/login", {
        "username": "Owner", "password": password.read_text()
    })
    assert get("auth/status")["identity"]["owner"]
    assert get("health")["status"] == "ok"
    if phase == "empty":
        assert not get("libraries") and not get("browse")["entries"]
        print("Verified first owner, protected API and empty input folder")
        return

    assert any(item["name"] == "Harbour.mp4" for item in get("browse")["entries"])
    if phase == "scan":
        library = post("libraries", {"name": "Short films", "type": "movies", "path": ".", "paths": ["."]})
        job = post(f"libraries/{library['id']}/scan", {"scan_type": "full"})
        for _ in range(90):
            job = get(f"scan-jobs/{job['id']}")
            if job["status"] in ("completed", "failed", "canceled"):
                break
            time.sleep(1)
        assert job["status"] == "completed" and not job["analysis_failed"], job["status"]

    library, = get("libraries")
    assert library["file_count"] == 1 and library["name"] == "Short films"
    movie, = get(f"libraries/{library['id']}/files")["items"]
    assert movie["filename"] == "Harbour.mp4" and movie["scan_status"] == "ready"
    assert 1.8 < movie["duration"] < 2.2 and movie["video_codec"]
    page.goto("/storage-map", wait_until="domcontentloaded")
    expect(page.get_by_text("Storage Map", exact=True).first).to_be_visible()
    expect(page.get_by_text("Harbour.mp4", exact=True).first).to_be_visible()
    print(phase, "verified local owner login, ffprobe metadata and Storage Map")


def main():
    domain, phase, tmp = sys.argv[1:]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    owner = sys.stdin.readline().strip()
    base = "https://" + domain
    origin = base + ":18964"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US")
        ctx.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
        api = ctx.request
        for path in ("/", "/api/auth/status", "/api/libraries", "/api/files/1", "/storage-map"):
            result = api.get(path, max_redirects=0)
            assert result.status in (301, 302, 303, 307, 308) and "/app-auth" in result.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify(page, origin, phase, Path(tmp))
        browser.close()


if __name__ == "__main__":
    main()
