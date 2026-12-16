"""Exercise the installed Metabase instance and its own sample database."""
import json
from pathlib import Path
import secrets
import sys

from playwright.sync_api import expect, sync_playwright

domain, stage, fixture = sys.argv[1:]
origin = f"https://{domain}:18289"
umbrel = f"https://{domain}"
owner_password = sys.stdin.readline().strip()
state = Path(fixture) / "metabase.json"
name = "Umbrel dashboard test"
email = "analyst@example.org"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for location in ("/", "/api/session/properties", "/api/dashboard"):
        assert api.get(location, max_redirects=0).status == 302, location
    assert api.post(umbrel + "/trpc/user.login", data={"password": owner_password},
                    headers={"Origin": umbrel}).ok

    def request(method, path, body=None):
        response = api.fetch("/api/" + path, method=method, data=body,
                             headers={"Origin": origin}, timeout=60000)
        assert response.ok, (method, path, response.status)
        return response.json()

    assert request("GET", "health")["status"] == "ok"
    assert api.get("/api/dashboard").status == 401
    settings = request("GET", "session/properties")
    print("Both Umbrel and Metabase protect the dashboard over HTTPS")
    if stage == "install":
        password = "Umbrel4!" + secrets.token_hex(18)
        request("POST", "setup", {
            "token": settings["setup-token"],
            "user": {"email": email, "password": password, "first_name": "Sample", "last_name": "Analyst"},
            "prefs": {"site_name": "Umbrel test"},
        })
        databases = request("GET", "database")["data"]
        sample = next(db["id"] for db in databases if db.get("is_sample"))
        card = request("POST", "card", {
            "name": "Sample calculation", "display": "scalar", "visualization_settings": {},
            "dataset_query": {"database": sample, "type": "native", "native": {"query": "SELECT 6 * 7 AS answer"}},
        })["id"]
        dashboard = request("POST", "dashboard", {"name": name})["id"]
        request("PUT", f"dashboard/{dashboard}", {
            "dashcards": [{"id": -1, "card_id": card, "row": 0, "col": 0, "size_x": 8, "size_y": 6}],
        })
        state.write_text(json.dumps([password, card, dashboard]))
    else:
        assert not settings.get("setup-token")
        password, card, dashboard = json.loads(state.read_text())
        request("POST", "session", {"username": email, "password": password})
    assert request("GET", "user/current")["is_superuser"]
    assert request("GET", f"dashboard/{dashboard}")["dashcards"][0]["card_id"] == card
    rows = request("POST", f"card/{card}/query", {"parameters": []})["data"]["rows"]
    assert rows == [[42]], rows
    print("Verified saved SQL question and dashboard membership")
    page = context.new_page()
    assert page.goto(f"/dashboard/{dashboard}", wait_until="domcontentloaded").ok
    expect(page.get_by_text(name, exact=True).first).to_be_visible(timeout=60000)
    expect(page.get_by_text("42", exact=True).first).to_be_visible(timeout=60000)
    print("Chromium rendered the dashboard with the expected query result")
    browser.close()
