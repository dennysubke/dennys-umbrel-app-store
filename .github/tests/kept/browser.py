"""Exercise Kept's web app and a separate native API client over Umbrel HTTPS."""
import sys

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28393"
owner, password = (sys.stdin.readline().strip() for _ in range(2))
first = phase == "install"
credentials = {"username": "writer", "password": password}
title = "Ferry checklist"
payload = b"Two bikes and a tent"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    client = pw.request.new_context(base_url=origin)
    for path in ("/", "/setup", "/api/setup/admin", "/api/setup/restore",
                 "/api/setup/2fa/generate", "/api/admin/backup/status"):
        r = client.get(path, max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert client.get("/api/setup/status").json()["hasUsers"] == (not first)
    assert client.get("/api/notes", max_redirects=0).status == 401
    if first:
        assert api.post("/api/setup/restore", data={}).status == 403
    health = api.get("/api/health").json()
    assert health["status"] == "ok" and all(health["checks"].values())
    print("Kept", health["version"], "has a writable database and data directory")

    page = context.new_page()
    page.set_default_timeout(30000)
    page.goto("/", wait_until="domcontentloaded")
    page.locator("input[name=username]").fill(credentials["username"])
    page.locator("input[name=password]").fill(password)
    if first:
        page.locator("input[name=confirmPassword]").fill(password)
    with page.expect_response("**/api/auth/browser/login") as signed_in:
        page.locator("form button[type=submit]").click()
    assert signed_in.value.ok
    expect(page.locator("body")).to_contain_text("Reminders", timeout=30000)
    cookie = next(c for c in context.cookies(origin) if c["name"] == "kept.browser")
    assert cookie["secure"] and cookie["httpOnly"]
    session = api.get("/api/auth/browser/session").json()
    assert session["authenticated"] and session["user"]["role"] == "admin"
    assert api.post("/api/setup/admin", data=credentials).status == 409
    assert api.post("/api/notes", data={"noteTitle": "No CSRF token"}).status == 403
    assert api.get("/api/settings/registration").json()["selfRegistrationEnabled"] is False
    # Open a cookie-authenticated socket through the actual app gateway.
    assert page.evaluate("""() => new Promise(resolve => {
        const ws = new WebSocket('wss://' + location.host + '/api/realtime')
        const timer = setTimeout(() => { ws.close(); resolve(false) }, 15000)
        ws.onmessage = event => {
            clearTimeout(timer)
            resolve(JSON.parse(event.data).type === 'ready')
            ws.close()
        }
        ws.onerror = () => resolve(false)
    })""")
    print("Administrator login, session cookies, CSRF and live updates passed")

    # This client has no Umbrel cookie. Both mobile platforms use Kept tokens.
    token = client.post("/api/auth/login", data=credentials).json()["token"]
    headers = {"Authorization": "Bearer " + token}
    for source in ("capacitor://localhost", "https://localhost"):
        r = client.get("/api/client/capabilities", headers={**headers, "Origin": source})
        assert r.ok and r.headers["access-control-allow-origin"] == source
    csrf = {"X-CSRF-Token": session["csrfToken"]}
    if first:
        note = {"noteTitle": title, "isCbox": True,
                "checkBoxes": [{"id": 1, "data": "Book tickets", "done": False}]}
        r = client.post("/api/notes", data=note, headers=headers)
        assert r.status == 201
        created = r.json()
        file = {"name": "booking.txt", "mimeType": "text/plain", "buffer": payload}
        r = client.post(f"/api/notes/{created['id']}/attachments", headers=headers, multipart={"file": file})
        assert r.status == 201
        backup = api.post("/api/admin/backup/now", headers=csrf, data={})
        assert backup.ok and backup.json()["filename"].endswith(".sqlite")
        archive = api.post("/api/admin/backup/full", headers=csrf, data={}).json()
        assert archive["filename"].endswith(".zip")
        download = api.get("/api/admin/backup/download/" + archive["filename"])
        assert download.ok and download.body().startswith(b"PK")
    notes = client.get("/api/notes", headers=headers).json()
    row, = [n for n in notes if n["noteTitle"] == title]
    note = api.get(f"/api/notes/{row['id']}").json()
    assert note["checkBoxes"][0]["data"] == "Book tickets"
    attachment, = note["attachments"]
    url = f"/api/attachments/{attachment['id']}"
    assert client.get(url).status == 401
    assert client.get(url, headers=headers).body() == payload
    assert api.get(url).body() == payload
    assert api.get("/api/admin/backup/status").json()["files"]
    page.reload(wait_until="domcontentloaded")
    expect(page.get_by_text(title, exact=True).first).to_be_visible(timeout=30000)
    print("Verified checklist, attachment and database backup on", phase)
    client.dispose()
    browser.close()
