"""Verify editor and display access in separate browsers through Umbrel HTTPS."""
import base64
import secrets
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

domain, stage, folder = sys.argv[1:]
dashboard = "https://" + domain
origin = dashboard + ":8841"
install = stage == "install"
owner = sys.stdin.read()
saved = Path(folder) / "editor"
if install:
    saved.write_text(secrets.token_hex(18))
email = "editor@example.invalid"
photo = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
expect.set_options(timeout=30000)


def update(client, text):
    widget = {"i": "heading", "type": "TextWidget.tsx", "x": 1, "y": 1, "w": 20,
              "h": 6, "config": {"text": text}}
    result = client.post("/api/layout/sync", data={"dashboardId": "kitchen", "layout": [widget]})
    assert result.ok and result.json()["success"], result.status


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    editor = browser.new_context(base_url=origin, locale="en-US")
    client = editor.request
    for url in ["/", "/api/auth/me", "/view/kitchen", "/api/layout/get?dashboardId=kitchen",
                "/api/uploads/family.png", "/socket.io/?EIO=4&transport=polling"]:
        assert client.get(url, max_redirects=0).status in (301, 302, 303, 307, 308, 401, 403), url
    assert client.post(dashboard + "/trpc/user.login", data={"password": owner},
                       headers={"Origin": dashboard}).ok
    assert client.get("/api/version").json()["version"] == "1.5.16"
    assert client.get("/api/auth/me").json()["needsSetup"] is install
    # Copy the Umbrel session before creating an editor session.
    screen = browser.new_context(base_url=origin, storage_state=editor.storage_state())
    print("Umbrel access verified", stage)

    page = editor.new_page()
    page.goto("/", wait_until="domcontentloaded")
    page.locator('input[type=email]').fill(email)
    fields = page.locator('input[type=password]')
    expect(fields).to_have_count(2 if install else 1)
    for field in fields.all():
        field.fill(saved.read_text())
    page.locator('button[type=submit]').click()
    page.wait_for_url(origin + "/editor**", wait_until="domcontentloaded")
    assert client.get("/api/auth/me").json()["user"]["role"] == "admin"
    assert any(c["name"] == "magic_session" and c["secure"] and c["httpOnly"] for c in editor.cookies())
    assert screen.request.get("/api/dashboards").status == 401
    assert screen.request.post("/api/auth/setup", data={}).status == 403
    assert screen.request.post("/api/layout/sync", data={}).status == 401
    print("Editor and display permissions verified", stage)
    if install:
        result = client.post("/api/dashboards", data={
            "id": "kitchen", "name": "Kitchen", "orientation": "landscape"})
        assert result.ok and result.json()["id"] == "kitchen", result.status
        update(client, "Family breakfast")
        result = client.post("/api/uploads", multipart={
            "file": {"name": "family.png", "mimeType": "image/png", "buffer": photo}})
        assert result.ok and result.json()["url"] == "/api/uploads/family.png", result.status

    assert screen.request.get("/api/uploads/family.png").body() == photo
    assert any(d["id"] == "kitchen" for d in client.get("/api/dashboards").json())
    display = screen.new_page()
    with display.expect_response(lambda r: r.url == origin + "/api/version" and r.ok):
        display.goto("/view/kitchen", wait_until="domcontentloaded")
    if install:
        expect(display.get_by_text("Family breakfast", exact=True)).to_be_visible()
        update(client, "Family dinner")
    expect(display.get_by_text("Family dinner", exact=True)).to_be_visible()
    print("Verified photo and live layout", stage)
    page.goto("/", wait_until="domcontentloaded")
    page.wait_for_url(origin + "/editor**", wait_until="domcontentloaded")
    browser.close()
