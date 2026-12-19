"""Exercise the browser and the API over the same authenticated Umbrel HTTPS route."""
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import quote, urlsplit

from playwright.sync_api import expect, sync_playwright


domain, phase, folder = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18517"
owner, admin, password = sys.stdin.read().splitlines()
email = "writer@example.com"
record = Path(folder) / "document.json"
marker = "umbrelnotebook" + "workshop"
attachment = b"Schedule and packing list\n"
fresh = phase == "install"


def checked(response):
    assert response.ok, response.status
    data = response.json()
    assert data.get("code") == 0, data.get("code")
    return data["data"]


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 960})
    api = context.request
    outside = pw.request.new_context(base_url=origin)
    for route in ["/app", "/login", "/console", "/api/health", "/gotrue/health", "/minio-api/appflowy/"]:
        assert outside.get(route, max_redirects=0).status in (302, 303, 307, 308, 401, 403), route
    outside.dispose()
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/api/health").ok and api.get("/gotrue/health").ok
    assert api.get("/console").ok
    assert api.get("/minio/").status == 404
    grant = "/gotrue/token?grant_type=password"
    administrator = api.post(grant, data={"email": "admin@example.com", "password": admin})
    assert administrator.ok and administrator.json()["access_token"]
    print("Verified Umbrel access control and separate console credentials")

    page = context.new_page()
    page.set_default_timeout(45000)
    received = []

    def watch(socket):
        if urlsplit(socket.url).path.startswith("/ws"):
            socket.on("framereceived", lambda _: received.append(True))

    page.on("websocket", watch)
    page.on("response", lambda r: print("HTTP", r.status, urlsplit(r.url).path.split("/")[1][:20])
            if r.status >= 400 else None)
    page.goto("/app", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && !!crypto.randomUUID")
    field = page.get_by_test_id
    if fresh:
        field("login-create-account-button").click()
        field("signup-email-input").fill(email)
        field("signup-password-input").fill(password)
        field("signup-confirm-password-input").fill(password)
        with page.expect_response("**/gotrue/signup*") as signup:
            field("signup-submit-button").click()
        assert signup.value.ok, signup.value.status
        print("Created local workspace account")
    else:
        denied = api.post("/gotrue/signup", data={"email": "blocked@example.com", "password": password})
        assert denied.status in (400, 403, 422) and "disabled" in denied.text().lower(), denied.status
        field("login-email-input").fill(email)
        field("login-password-button").click()
        field("password-input").fill(password)
        field("password-submit-button").click()
    expect(page).to_have_url(re.compile(re.escape(origin) + r"/app/[0-9a-f-]{36}"), timeout=60000)
    expect(field("current-workspace-name").first).to_be_visible(timeout=60000)
    wid = urlsplit(page.url).path.split("/")[2]
    print("Opened workspace on the Umbrel origin")
    token = api.post(grant, data={"email": email, "password": password}).json()["access_token"]
    headers = {"Authorization": "Bearer " + token, "x-platform": "web", "device-id": "umbrel-test"}
    prefix = f"/api/workspace/{wid}"
    if fresh:
        folder_data = checked(api.get(prefix + "/folder?depth=2", headers=headers))
        parent = next(v for v in folder_data["children"] if v["name"] == "General")
        created = checked(api.post(prefix + "/page-view", headers=headers, data={
            "parent_view_id": parent["view_id"], "layout": 0, "name": "Workshop",
            "page_data": {"type": "page", "children": [{"type": "paragraph", "data": {
                "delta": [{"insert": "Packing list for " + marker}]}}]},
        }))
        doc = created["view_id"]
        grid = checked(api.post(prefix + "/page-view", headers=headers, data={
            "parent_view_id": parent["view_id"], "layout": 1, "name": "Schedule",
        }))
        assert grid["database_id"]
        blob = checked(api.put(f"/api/file_storage/{wid}/v1/blob/{doc}", data=attachment,
                               headers={**headers, "Content-Type": "text/plain"}))
        state = {"workspace": wid, "page": doc, "file": blob["file_id"], "grid": grid["view_id"]}
        record.write_text(json.dumps(state))
        print("Created a document, grid and attachment")
    else:
        state = json.loads(record.read_text())
        assert state["workspace"] == wid
        doc = state["page"]
    grid = checked(api.get(prefix + "/page-view/" + state["grid"], headers=headers))
    assert grid["view"]["name"] == "Schedule"
    download = api.get(f"/api/file_storage/{wid}/v1/blob/{doc}/" + quote(state["file"], safe=""), headers=headers)
    assert download.ok and download.body() == attachment, download.status
    page.goto(f"/app/{wid}/{doc}", wait_until="domcontentloaded")
    editor = field("editor-content").last
    expect(editor).to_contain_text(marker, timeout=60000)
    if fresh:
        editor.click()
        page.keyboard.press("Control+End")
        page.keyboard.press("Enter")
        page.keyboard.type("Bring a pencil", delay=35)
    expect(editor).to_contain_text("Bring a pencil", timeout=30000)
    for _ in range(60):
        if received:
            break
        page.wait_for_timeout(500)
    assert received, "No live document traffic"
    print("Verified document text, attachment and WebSocket traffic")
    if fresh:
        for _ in range(60):
            results = api.get(f"/api/search/{wid}?query={marker}&mode=keyword&limit=20", headers=headers)
            if results.ok and doc in results.text():
                break
            time.sleep(3)
        else:
            raise AssertionError("Keyword index did not return this document")
        print("Verified keyword search")
    browser.close()
