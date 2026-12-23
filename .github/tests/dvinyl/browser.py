"""Install DVinyl on a disposable Umbrel and check a collection without provider keys."""
import io
import json
import sys
import zipfile
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:3099"
owner, admin = [sys.stdin.readline().strip() for _ in range(2)]
email = "collector@example.test"
title = "Harbour Lights"
expect.set_options(timeout=35000)


def check_access(api):
    for path in ("/", "/setup", "/backup/export", "/api/item-images/upload"):
        r = api.get(path, max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok


def enter(page):
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open DVinyl", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if phase == "install":
        expect(page).to_have_url(origin + "/setup")
        page.locator('#setupForm input[name="username"]').fill("collector")
        page.locator("#confirmPassword").fill(admin)
    else:
        expect(page).to_have_url(origin + "/login")
    page.locator('form input[name="email"]').fill(email)
    page.locator('form input[name="password"]').fill(admin)
    page.locator('form button[type="submit"]').click()
    page.wait_for_url(origin + "/dashboard", wait_until="domcontentloaded")
    cookie = next(c for c in page.context.cookies() if c["name"] == "jwt")
    assert cookie["secure"] and cookie["httpOnly"]
    assert page.request.get("/setup", max_redirects=0).headers["location"].endswith("/login")


def add_item(api, picture):
    response = api.post("/create-plugin/save", data={
        "label": "Prints", "id": "prints", "creatorLabel": "Artist",
        "icon": "fa-camera", "features": {"location": True},
    })
    assert response.ok and response.json()["id"] == "prints", response.status
    assert 'action="/save-prints"' in api.get("/manual-add?type=prints").text()
    upload = api.post("/api/item-images/upload", multipart={
        "image": {"name": "cover.jpg", "mimeType": "image/jpeg", "buffer": picture}
    })
    assert upload.status == 201
    response = api.post("/save-prints", form={
        "title": title, "creator": "Studio", "location": "Blue drawer",
        "quantity": "1", "cover_image": upload.json()["url"]
    }, max_redirects=0)
    assert response.status == 302 and "/collection" in response.headers["location"]


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block",
                                  viewport={"width": 1440, "height": 960})
    context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
    api = context.request
    check_access(api)
    page = context.new_page()
    enter(page)
    print(phase, "verified HTTPS, Umbrel access and administrator login")
    picture = api.get("/ressources/no-pp.jpg").body()
    assert picture.startswith(bytes.fromhex("ffd8ff"))
    if phase == "install":
        add_item(api, picture)
        run = api.post("/admin/instance/backups/run", max_redirects=0)
        assert run.status == 302 and "backup_started" in run.headers["location"]
    page.goto("/collection?type=prints", wait_until="domcontentloaded")
    expect(page.locator("#shelfResults")).to_contain_text(title)
    assert 'action="/save-prints"' in api.get("/manual-add?type=prints").text()
    with zipfile.ZipFile(io.BytesIO(api.get("/backup/export-archive").body())) as archive:
        data = json.loads(archive.read("backup.json"))
        assert data["metadata"]["version"] == "4.0.1"
        assert data["users"][0]["isAdmin"] and data["users"][0]["email"] == email
        assert data["customPlugins"][0]["id"] == "prints"
        item, = data["albums"]
        assert item["title"] == title and item["location"] == "Blue drawer"
        image = item["cover_image"]
        assert image.startswith("/uploads/items/")
        assert api.get(image).body() == picture == archive.read("images/" + image.split("/")[-1])
    print(phase, "verified custom type, item, uploaded cover and ZIP export")
    browser.close()
