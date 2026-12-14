"""Check the real app through Umbrel in a fresh browser on each boot."""
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

domain, phase, folder = sys.argv[1:]
dashboard = f"https://{domain}"
origin = dashboard + ":18274"
local = domain == "localhost"
photo_file = Path(folder) / "photo-path"
day = "2026-12-16"
expect.set_options(timeout=30000)


def create_wardrobe(page, client):
    page.goto("/wardrobe/new")
    page.locator('input[name="name"]').fill("Harbor jacket")
    page.locator('input[name="category"]').fill("outerwear")
    page.locator('input[name="size"]').fill("M")
    page.locator('form[action="/wardrobe"] button[type="submit"]').click()
    expect(page.locator("#photoInput")).to_be_attached()
    garment = page.url.split("?")[0].split("/")[-1]
    assert garment.isdigit()
    image = client.get("/assets/lazztech_icon.png").body()
    assert image.startswith(b"\x89PNG")
    # Use the normal no-background-removal upload, without downloading ML weights.
    page.locator("#bgRemovalToggle").uncheck()
    page.locator("#photoInput").set_input_files(
        {"name": "jacket.png", "mimeType": "image/png", "buffer": image}
    )
    page.locator("#photoBtn").click()
    expect(page.locator('main img[src^="/file/"]').first).to_be_visible()
    page.goto("/outfits/new")
    expect(page.locator(".outfit-name")).to_have_text("Harbor jacket")
    page.locator('input[name="name"]').fill("Harbor walk")
    page.locator('input[name="scheduleDate"]').fill(day)
    page.locator('form[action="/outfits"] button[type="submit"]').click()
    expect(page.locator("main")).to_contain_text("Harbor walk")
    page.goto("/calendar?week=" + day)
    worn = page.locator('form[action$="/worn"] button')
    expect(worn).to_have_count(1)
    worn.click()
    expect(worn).to_contain_text("✓")


def verify_wardrobe(page, client):
    page.goto("/wardrobe?keyword=Harbor")
    expect(page.locator("main h2")).to_have_text("Harbor jacket")
    photo = page.locator("main img").first
    expect(photo).to_be_visible()
    assert photo.evaluate("async el => {await el.decode(); return el.naturalWidth > 0}")
    src = photo.get_attribute("src")
    assert re.fullmatch(r"/file/nobg/[0-9a-f-]+\.webp", src)
    if phase == "install":
        photo_file.write_text(src)
    assert src == photo_file.read_text()
    assert client.get(src).body()[8:12] == b"WEBP"
    page.goto("/outfits")
    page.get_by_role("link", name="Harbor walk").click()
    expect(page.locator("main")).to_contain_text("Harbor jacket")
    share = page.locator('[onclick*="clipboard.writeText"]').first
    assert origin + "/share?shareableId=" in share.get_attribute("onclick")
    page.goto("/calendar?week=" + day)
    expect(page.locator('form[action$="/worn"] button')).to_contain_text("✓")
    expect(page.locator('#week-grid img')).to_have_attribute("src", src)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto("/wardrobe")
    expect(page.get_by_text("Harbor jacket", exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.wait_for_function("navigator.serviceWorker && navigator.serviceWorker.controller !== null")


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None)
    ctx = browser.new_context(base_url="http://127.0.0.1:43889" if local else origin,
                              locale="en-US", timezone_id="UTC")
    client = ctx.request
    if not local:
        protected = ["/wardrobe", "/outfits", "/calendar", "/share", "/sw.js"]
        if phase == "restart":
            src = photo_file.read_text()
            protected.extend([src, src.replace("/nobg/", "/")])
        for path in protected:
            assert client.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403), path
        assert client.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read()},
                           headers={"Origin": dashboard}).ok
    assert client.get("/manifest.json").json()["start_url"] == "/wardrobe"
    assert client.get("/auth/register", max_redirects=0).status == 302
    assert client.get("/wardrobe?keyword=closet-query-marker",
                      headers={"X-Privacy-Test": "closet-header-marker"}).ok
    page = ctx.new_page()
    if phase == "install":
        create_wardrobe(page, client)
    verify_wardrobe(page, client)
    browser.close()
    print("Verified garment, image, outfit, local share URL, calendar and PWA after", phase)
