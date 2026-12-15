"""Check the HTTPS UI and API using a private, address-free test device."""
import base64
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

base, stage, upload = sys.argv[1:]
password = sys.stdin.readline().rstrip("\n")
image = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUB"
    "AScY42YAAAAASUVORK5CYII="
)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(base_url=base)
    sockets = []
    page.on("websocket", lambda socket: sockets.append(socket))
    api = page.request
    assert api.get("/api/v1/health").json()["status"] == "ok"
    assert api.get("/api/v1/designs").status in (401, 403)
    assert api.post("/api/v1/auth/login", data={"username": "admin", "password": "admin"}).status == 401
    page.goto("/")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(password)
    with page.expect_response(lambda r: r.url.endswith("/api/v1/auth/login")) as login:
        page.locator('button[type="submit"]').click()
    headers = {"Authorization": "Bearer " + login.value.json()["access_token"]}
    page.get_by_text("Device Inventory", exact=True).first.wait_for()
    page.get_by_text("v3.8.0", exact=True).first.wait_for()

    if stage == "install":
        design = api.post("/api/v1/designs", headers=headers, data={"name": "Workshop"})
        assert design.status == 201
        created = api.post("/api/v1/nodes", headers=headers, data={
            "label": "Workshop storage", "type": "nas", "design_id": design.json()["id"],
        })
        assert created.status == 201
        media = api.post("/api/v1/media/upload", headers=headers, multipart={
            "file": {"name": "plan.png", "mimeType": "image/png", "buffer": image}
        })
        assert media.ok
        Path(upload).write_text(media.json()["url"])
    designs = api.get("/api/v1/designs", headers=headers).json()
    assert any(d["name"] == "Workshop" and d["node_count"] == 1 for d in designs)
    assert api.get(Path(upload).read_text(), headers=headers).body() == image
    page.get_by_text("Device Inventory", exact=True).first.click()
    page.get_by_text("Workshop storage", exact=True).first.wait_for(timeout=15000)
    # A rejected Origin or invalid bearer token closes an upgraded socket with 1008.
    page.wait_for_timeout(1200)
    assert any(ws.url.endswith("/api/v1/status/ws/status") and not ws.is_closed() for ws in sockets)
    print("Verified authentication, status socket, saved inventory and uploaded plan after", stage)
    browser.close()
