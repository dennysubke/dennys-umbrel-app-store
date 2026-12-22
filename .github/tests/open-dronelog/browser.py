"""Exercise the published web UI, the logbook API and both import paths."""
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28399"
owner, initial, changed = (sys.stdin.readline().strip() for _ in range(3))
first = phase == "install"
sample = Path(__file__).with_name("Harbour.csv")

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ("/", "/api/profiles", "/api/flights", "/api/import", "/mcp"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/api/profiles/has_master_password").json() is True
    assert api.get("/api/profiles").json() == [{"name": "default", "hasPassword": True}]
    assert api.get("/api/flights").status == 401
    assert api.post("/api/profiles/switch", data={"name": "Second", "create": True}).status == 403
    if not first:
        assert api.post("/api/profiles/switch", data={"name": "default", "password": initial}).status == 401

    page = context.new_page()
    # Do not send the synthetic flight's coordinates to map or weather providers.
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
    page.goto("/", wait_until="domcontentloaded")
    password = page.locator('input[type="password"]').first
    password.fill(initial if first else changed)
    with page.expect_response(lambda r: r.url.endswith("/api/flights") and r.ok) as unlocked:
        password.press("Enter")
    assert unlocked.value.ok
    headers = {"X-Session": unlocked.value.request.header_value("x-session")}
    expect(page.get_by_text("Overview", exact=True).first).to_be_visible(timeout=30000)
    sync = api.get("/api/sync/config", headers=headers).json()
    assert sync["syncPath"] == (None if first else "/flight-logs") and not sync["autoSync"]
    if first:
        assert api.get("/api/flights", headers=headers).json() == []
        with page.expect_response("**/api/import") as imported:
            page.locator('input[type="file"][accept*=".csv"]').first.set_input_files(sample)
        assert imported.value.ok and imported.value.json()["pointCount"] == 12
    expect(page.get_by_text("Harbour", exact=True).first).to_be_visible(timeout=30000)
    flights = api.get("/api/flights", headers=headers).json()
    assert len(flights) == (2 if phase == "restart" else 1)
    flight = next(f for f in flights if f["fileName"] == "Harbour.csv")
    assert flight["pointCount"] == 12 and flight["maxAltitude"] == 25
    if first:
        assert api.post("/api/profiles/set_password", data={
            "profile": "default", "current_password": initial, "new_password": changed,
        }).json() is True
        assert api.get("/api/flights", headers=headers).status == 401
    elif phase == "folder":
        result = api.post("/api/sync", headers=headers).json()
        assert result["processed"] == 1 and not result["errors"]
        assert api.post("/api/sync", headers=headers).json()["processed"] == 0
    else:
        assert {f["fileName"] for f in flights} == {"Harbour.csv", "Valley.csv"}
    print("Verified profile protection, flight log and telemetry for", phase)
    browser.close()
