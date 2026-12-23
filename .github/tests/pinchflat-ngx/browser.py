"""Use an FFmpeg test clip and an archived source. No YouTube account is needed."""
import re
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:8930"
owner = sys.stdin.readline().strip()
expect.set_options(timeout=30000)


def check_access(context):
    api = context.request
    for path in ("/", "/api/media", "/api/media_profiles", "/settings", "/sources"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok


def import_video(page):
    page.locator('a[href="/media_profiles/new"]').first.click()
    page.locator("#media_profile_name").fill("Travel videos")
    page.get_by_role("button", name="Save media profile", exact=True).click()
    expect(page.get_by_text("Media profile created successfully.")).to_be_visible()
    page.goto("/sources/archived/new")
    page.locator("#source_custom_name").fill("Local archive")
    page.locator("#source_collection_id").fill("UC1234567890123456789012")
    page.get_by_role("button", name="Create Archived Channel").click()
    page.locator("#local-import-directory").fill("Demo")
    page.get_by_role("button", name="Preview Import").click()
    expect(page.get_by_text("1 ready to import", exact=False)).to_be_visible()
    page.get_by_role("button", name="Import Matching Files").click()
    page.wait_for_url(re.compile(r"/sources/\d+$"))


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block",
                                  viewport={"width": 1490, "height": 920})
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    check_access(context)
    context.add_cookies([{"name": "_pinchflat_key", "value": "classic", "url": origin}])
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Pinchflat-NGX", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if phase == "install":
        import_video(page)
    page.goto("/sources")
    page.locator("[data-phx-session].phx-connected").first.wait_for(state="attached")
    cookies = {c["name"]: c for c in context.cookies(origin)}
    assert cookies["_pinchflat_key"]["value"] == "classic"
    session = cookies["_pinchflat_ngx_key"]
    assert session["secure"] and session["httpOnly"]
    api = context.request
    assert api.get("/healthcheck").json()["status"] == "ok"
    profile, = api.get("/api/media_profiles").json()["data"]
    assert profile["name"] == "Travel videos"
    item, = api.get("/api/media").json()["data"]
    assert item["title"] == "Harbour lights" and item["media_filepath"] == "/downloads/Demo/Harbour.mp4"
    media = api.get(f'/media/{item["uuid"]}/stream', headers={"Range": "bytes=0-63"})
    assert media.status == 206 and len(media.body()) == 64 and b"ftyp" in media.body()
    print(phase, "verified separate cookies, LiveView, profile, imported video and HTTP range playback")
    browser.close()
