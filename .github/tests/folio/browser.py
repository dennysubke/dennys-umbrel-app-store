"""Access a throwaway Folio installation through the real Umbrel gateway."""
import json
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright


domain, phase, folder = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:4870"
owner, password = sys.stdin.read().splitlines()
fresh = phase == "install"
record = Path(folder) / "wiki.json"
marker = "The workshop starts on Friday"
email = "editor@example.org"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    client = pw.request.new_context(base_url=origin)
    for route in ["/", "/api/auth/state", "/api/auth/setup", "/api/me/tokens", "/public/wiki"]:
        assert client.get(route, max_redirects=0).status in (302, 303, 307, 308, 401, 403), route
    challenge = client.post("/mcp", data={}, max_redirects=0)
    assert challenge.status == 401 and "Bearer" in challenge.headers.get("www-authenticate", "")
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/api/health").json()["ok"]
    assert api.get("/api/auth/state").json()["needsSetup"] == fresh

    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && !!crypto.randomUUID")
    if fresh:
        page.locator('input[autocomplete="name"]').fill("Folio Editor")
    page.locator('input[type="email"]').fill(email)
    page.locator('input[type="password"]').fill(password)
    with page.expect_response("**/api/auth/" + ("setup" if fresh else "login")) as response:
        page.locator('form button[type="submit"]').click()
    assert response.value.ok
    assert api.get("/api/auth/state").json()["user"]["isAdmin"]
    assert any(c["name"] == "folio_session" and c["secure"] and c["httpOnly"] for c in context.cookies())
    mode = api.get("/api/config").json()["newPageMode"]
    assert mode == ("reading" if fresh else "live"), mode
    if fresh:
        space = api.post("/api/spaces", data={"name": "Workshop"}).json()["slug"]
        doc = api.post("/api/pages", data={"space": space, "parentPath": "", "title": "Agenda"}).json()
        page_id = doc["id"]
        assert api.put(f"/api/pages/{page_id}", data={"markdown": f"# Agenda\n\n{marker}\n"}).ok
        link = api.post(f"/api/pages/{page_id}/shares", data={"mode": "view"}).json()["url"]
        assert link.startswith(origin + "/share/")
        assert client.get(link, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
        record.write_text(json.dumps([space, page_id]))
    else:
        space, page_id = json.loads(record.read_text())
    assert marker in api.get(f"/api/pages/{page_id}").text()
    page.goto(f"/s/{space}/p/{page_id}", wait_until="domcontentloaded")
    expect(page.get_by_text(marker, exact=False).first).to_be_visible(timeout=30000)
    assert page.evaluate("""id => new Promise(resolve => {
        const ws = new WebSocket('wss://' + location.host + '/collab/' + encodeURIComponent(id));
        const timer = setTimeout(() => { ws.close(); resolve(false) }, 15000);
        ws.onmessage = () => { clearTimeout(timer); ws.close(); resolve(true) };
        ws.onerror = () => { clearTimeout(timer); resolve(false) };
    })""", page_id)
    # No Umbrel cookies on this separate HTTP client.
    token = api.post("/api/me/tokens", data={"name": "Reader", "scopes": ["read"]}).json()
    headers = {"Authorization": "Bearer " + token["token"], "Accept": "application/json, text/event-stream"}
    rpc = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
           "params": {"name": "list_spaces", "arguments": {}}}
    result = client.post("/mcp", data=rpc, headers=headers, max_redirects=0)
    assert result.ok and "Workshop" in result.text(), result.status
    assert api.delete("/api/me/tokens/" + token["id"]).ok
    assert client.post("/mcp", data=rpc, headers=headers).status == 401
    client.dispose()
    browser.close()
    print("Verified HTTPS login, wiki, live editing connection and MCP after", phase)
