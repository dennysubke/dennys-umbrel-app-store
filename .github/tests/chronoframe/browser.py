"""Check the real ChronoFrame UI and storage API through Umbrel's HTTPS gateway."""
import base64
import sys
import time

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28395"
owner, password = (sys.stdin.readline().strip() for _ in range(2))
credentials = {"email": "owner@example.com", "password": password}

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ("/", "/onboarding", "/api/wizard/submit", "/dashboard", "/api/photos/visible",
                 "/image/__photo__/Harbour/original", "/storage/photos/Harbour.png"):
        r = api.get(path, max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(30000)
    assert api.get("/api/photos").status == 401
    if phase == "install":
        page.goto("/", wait_until="domcontentloaded")
        expect(page.get_by_role("heading", name="Welcome to ChronoFrame")).to_be_visible()
        assert api.post("/api/wizard/submit", data={
            "admin": {**credentials, "username": "Owner"},
            "site": {"title": "Weekend trips", "slogan": "By the sea"},
            "storage": {"name": "Local", "config": {
                "provider": "local", "basePath": "/app/data/storage",
                "baseUrl": "/storage", "prefix": "photos/",
            }},
            "map": {"provider": "maplibre", "token": ""},
        }).ok
        image = page.evaluate("""() => {
            const c = document.createElement('canvas')
            c.width = 640
            c.height = 480
            const ctx = c.getContext('2d')
            ctx.fillStyle = '#095b79'
            ctx.fillRect(0,0,640,480)
            ctx.fillStyle = '#faeb90'
            ctx.fillRect(40,40,120,100)
            return c.toDataURL('image/png').split(',')[1]
        }""")
        png = base64.b64decode(image)
        plan = api.post("/api/photos", data={
            "fileName": "Harbour.png", "contentType": "image/png", "fileSize": len(png), "chunked": True,
        }).json()
        assert plan["upload"]["mode"] == "chunks"
        url = plan["upload"]["url"]
        assert url.startswith("/api/photos/chunks/")
        assert api.put(url + "?index=0", data=png, headers={"Content-Type": "application/octet-stream"}).ok
        assert api.post(url, data={}).json()["ok"]
        assert api.post("/api/queue/add-task", data={
            "payload": {"type": "photo", "storageKey": plan["fileKey"]},
        }).json()["success"]
        for _ in range(90):
            if api.get("/api/photos").json():
                break
            time.sleep(1)
        assert api.post("/api/albums", data={"title": "At the coast", "photoIds": ["Harbour"],
                                              "coverPhotoId": "Harbour"}).ok
        print("Created an admin, uploaded a PNG in chunks and added the processed image to an album")
    else:
        assert api.post("/api/login", data=credentials).ok
    assert api.get("/api/wizard/schema?namespace=admin").status == 403
    photo, = api.get("/api/photos").json()
    assert photo["width"] == 640 and photo["height"] == 480
    original = api.get(photo["originalUrl"])
    assert original.ok and original.body().startswith(b"\x89PNG")
    if phase == "install":
        assert original.body() == png
    thumbnail = api.get(photo["thumbnailUrl"])
    assert thumbnail.ok and thumbnail.body()[8:12] == b"WEBP"
    page.goto("/albums", wait_until="domcontentloaded")
    expect(page.get_by_text("At the coast", exact=True).first).to_be_visible(timeout=30000)
    print("Verified wizard closure, login, original, WebP thumbnail and album on", phase)
    browser.close()
