"""Exercise a fresh install and log back in after Umbrel restarts the app."""
import base64
import io
import sys
import zipfile

from playwright.sync_api import expect, sync_playwright

dashboard = f"https://{sys.argv[1]}"
origin = f"{dashboard}:8981"
stage = sys.argv[2]
account = {"username": "cook", "password": "Test-kitchen-32!"}
diary = "/api/diary/2026-03-20"
photo = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
expect.set_options(timeout=20000)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    viewport = {"width": 390, "height": 844} if stage == "settings" else {"width": 1280, "height": 850}
    context = browser.new_context(base_url=origin, locale="en-US", viewport=viewport)
    client = context.request
    for url in ("/", "/api/auth/status", "/api/diary", "/uploads/test.png"):
        assert client.get(url, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    assert client.post(dashboard + "/trpc/user.login", data={"password": "disposable-nutritrace-host"},
                       headers={"Origin": dashboard}).ok
    status = client.get("/api/auth/status").json()
    assert status["secure_cookies"] and not status["single_user_mode"]
    assert status["setup_required"] == (stage == "install")
    page = context.new_page()
    page.goto("/")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if stage == "install":
        expect(page.get_by_text("Create Your Account", exact=True)).to_be_visible()
        page.get_by_placeholder("admin", exact=True).fill(account["username"])
        for field in page.locator('input[type="password"]').all():
            field.fill(account["password"])
        page.get_by_text("Get Started", exact=True).click()
        expect(page.get_by_text("Welcome to NutriTrace", exact=True)).to_be_visible()
    else:
        assert client.get(diary).status == 401
        page.locator('input[autocomplete="username"]').fill(account["username"])
        page.locator('input[type="password"]').first.fill(account["password"])
        with page.expect_response("**/api/auth/login") as login:
            page.get_by_role("button", name="Sign In", exact=True).click()
        assert login.value.ok
        expect(page.get_by_text("Diary", exact=True).first).to_be_visible()
    assert any(c["name"] == "nt_token" and c["secure"] and c["httpOnly"] for c in context.cookies())
    me = client.get("/api/auth/me").json()
    assert me["user"]["role"] == "admin" and me["csrf"]
    csrf = {"X-CSRF-Token": me["csrf"]}
    if stage == "install":
        upload = client.post("/api/upload", headers=csrf, multipart={
            "file": {"name": "oats.png", "mimeType": "image/png", "buffer": photo}})
        assert upload.ok
        food = client.post("/api/foods", headers=csrf, data={
            "name": "Rolled oats", "portion": 60, "unit": "g", "nutrition": {"calories": 225},
            "img_url": upload.json()["url"]})
        assert food.ok
        assert client.put(diary, headers=csrf, data={
            "items": [{"uuid": "breakfast", "name": "Rolled oats", "food_server_id": food.json()["id"],
                       "meal": 0, "quantity": 1, "portion": 60, "unit": "g", "nutrition": {"calories": 225}}],
            "water": [{"uuid": "glass", "amount": 250, "time": "08:00"}], "notes": "Breakfast"}).ok
        assert client.post("/api/full-backup", headers=csrf).ok
    entry = client.get(diary).json()
    assert entry["items"][0]["name"] == "Rolled oats" and entry["water"][0]["amount"] == 250
    image_path = client.get("/api/foods").json()[0]["img_url"]
    assert entry["items"][0]["imgUrl"] == image_path
    assert entry["items"][0]["nutrition"]["calories"] == 225
    assert client.get(image_path).body() == photo
    backup, = client.get("/api/full-backup").json()
    data = client.get(f"/api/full-backup/{backup['filename']}/download").body()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert b"Rolled oats" in archive.read("database.json")
        assert archive.read("images/" + image_path.split("/")[-1]) == photo
    assert client.get("/uploads/backups/" + backup["filename"]).status == 404
    if stage == "settings":
        # Restore the downloaded archive after changing the disposable test diary.
        assert client.put(diary, headers=csrf, data={"notes": "Changed after backup"}).ok
        assert client.get(diary).json()["notes"] == "Changed after backup"
        restored = client.post("/api/full-backup/upload-restore", headers=csrf, multipart={
            "backup": {"name": "restore.zip", "mimeType": "application/zip", "buffer": data}})
        assert restored.ok and client.get(diary).json()["notes"] == "Breakfast"
        assert client.get(image_path).body() == photo
    page.wait_for_function("() => !!navigator.serviceWorker.controller")
    if stage == "restart":
        page.wait_for_load_state("networkidle")
        context.set_offline(True)
        page.reload()
        expect(page.get_by_text("Diary", exact=True).first).to_be_visible()
    browser.close()
    print("Verified HTTPS, account, food, diary, water, image and backup", stage)
