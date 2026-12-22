"""Use the HTTPS gateway as a browser and as an independent API client."""
import sys

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28396"
owner, initial, changed = (sys.stdin.readline().strip() for _ in range(3))
first = phase == "install"
title = "Distance conversion"
files = [
    {"file_name": "distance.py", "language": "python", "code": "def metres(km):\n    return km * 1000"},
    {"file_name": "test.py", "language": "python", "code": "from distance import metres\nassert metres(2) == 2000"},
]

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    client = pw.request.new_context(base_url=origin)
    for path in ("/", "/login", "/s/test", "/api/share/test", "/api/public/snippets",
                 "/api/auth/config", "/api/keys", "/api/admin/users"):
        r = client.get(path, max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    for path in ("/api/snippets", "/api/snippets/metadata", "/mcp"):
        assert client.get(path, max_redirects=0).status == 401, path
    cfg = api.get("/api/auth/config").json()
    assert cfg["hasUsers"] and cfg["allowPasswordChanges"] and not cfg["disableAccounts"]
    assert not cfg["allowNewAccounts"]
    assert api.post("/api/auth/anonymous", data={}).status == 403
    assert api.post("/api/auth/register", data={"username": "other", "password": changed}).status == 403
    if not first:
        assert api.post("/api/auth/login", data={"username": "admin", "password": initial}).status == 401

    page = context.new_page()
    page.set_default_timeout(30000)
    page.goto("/", wait_until="domcontentloaded")
    page.locator('form input[type="text"]').fill("admin")
    page.locator('form input[type="password"]').fill(initial if first else changed)
    with page.expect_response("**/api/auth/login") as signed_in:
        page.locator('form button[type="submit"]').click()
    assert signed_in.value.ok and signed_in.value.json()["user"]["is_admin"]
    expect(page.get_by_text("New snippet", exact=True).first).to_be_visible(timeout=30000)
    cookie = next(c for c in context.cookies(origin) if c["name"] == "bytestash_token")
    assert cookie["httpOnly"] and cookie["secure"]
    assert api.get("/api/admin/stats").ok

    if first:
        saved = api.post("/api/snippets", data={
            "title": title, "description": "Metric units", "categories": ["units"], "fragments": files,
        })
        assert saved.status == 201
        snippet_id = saved.json()["id"]
        assert api.patch(f"/api/snippets/{snippet_id}/pin", data={"is_pinned": True}).ok
        link = api.post("/api/share", data={"snippetId": snippet_id, "requiresAuth": True, "expiresIn": 600}).json()
        shared = "/api/share/" + link["id"]
        assert api.get(shared).json()["share"]["requiresAuth"]
        assert api.delete(shared).ok
        assert api.get(shared).status == 404
        page.reload(wait_until="domcontentloaded")
    expect(page.get_by_text(title, exact=True).first).to_be_visible(timeout=30000)
    key = api.post("/api/keys", data={"name": "integration"}).json()
    headers = {"x-api-key": key["key"]}
    snippets = client.get("/api/snippets", params={"language": "python", "search": "metres",
                                                    "searchCode": "true", "pinned": "true"}, headers=headers)
    assert snippets.ok, snippets.status
    snippet, = snippets.json()["data"]
    assert snippet["title"] == title and not snippet["is_public"]
    assert [{k: f[k] for k in files[0]} for f in snippet["fragments"]] == files
    assert client.get(f"/api/snippets/{snippet['id']}", headers=headers).json()["title"] == title
    mcp = client.post("/mcp", headers={"Authorization": "Bearer " + key["key"],
                                        "Accept": "application/json, text/event-stream"},
                      data={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
    assert mcp.ok and "list_snippets" in {t["name"] for t in mcp.json()["result"]["tools"]}
    assert api.delete("/api/keys/" + str(key["id"])).ok
    assert client.get("/api/snippets", headers=headers).status == 401
    assert client.post("/mcp", headers=headers, data={}).status == 401
    if first:
        assert api.post("/api/auth/change-password", data={"currentPassword": initial, "newPassword": changed}).ok
    print("Verified private web login, two files, search, sharing, REST and MCP key checks on", phase)
    browser.close()
