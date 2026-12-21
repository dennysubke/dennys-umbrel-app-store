"""Exercise the UI and a separate, cookie-free log shipper on a disposable Umbrel."""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

domain, stage, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18956"
password, owner_password = sys.stdin.read().splitlines()
project_file = Path(fixture, "project.json")
expect.set_options(timeout=30000)


def checked(response):
    assert response.ok, (response.url.split("?")[0], response.status)
    return response.json()


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    shipper = pw.request.new_context(base_url=origin)
    for route in ["/", "/login", "/api/v1/auth/config", "/api/v1/logs", "/api/v1/admin/settings", "/mcp"]:
        response = shipper.get(route, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], route
    paths = ["/api/v1/ingest", "/api/v1/ingest/single"]
    paths += [prefix + "/v1/otlp/" + signal for prefix in ("", "/api") for signal in ("logs", "traces", "metrics")]
    for path in paths:
        response = shipper.post(path, data={}, max_redirects=0)
        assert response.status == 401, (path, response.status)
    assert shipper.get(paths[0], max_redirects=0).status == 405
    print("Verified Umbrel access controls and rejection of unauthenticated ingestion")
    assert client.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
    assert checked(client.get("/health"))["version"] == "1.9.2"

    page = context.new_page()
    page.goto("/")
    page.locator("#email").fill("umbrel@logtide.local")
    page.locator("#password").fill(owner_password)
    with page.expect_response(lambda r: r.url == origin + "/api/v1/auth/login" and r.request.method == "POST") as login:
        page.locator('button[type="submit"]').first.click()
    session = checked(login.value)
    assert session["user"]["is_admin"]
    auth = {"Authorization": "Bearer " + session["session"]["token"]}
    print("Signed in with the generated administrator password over HTTPS")
    if stage == "install":
        page.locator("#org-name").fill("Umbrel CI")
        page.locator("#project-name").fill("Telemetry")
        page.get_by_role("button", name="Create workspace").click()
        key = page.get_by_test_id("api-key-value")
        expect(key).to_be_visible()
        write_key = key.inner_text().strip()
        assert write_key
        print("Created the first project and a write key through the browser")

    org, = checked(client.get("/api/v1/organizations", headers=auth))["organizations"]
    assert org["retentionDays"] == 30
    project, = checked(client.get("/api/v1/projects", params={"organizationId": org["id"]}, headers=auth))["projects"]
    assert project["name"] == "Telemetry"
    pid = project["id"]
    if stage == "install":
        project_file.write_text(json.dumps([pid, write_key]))
    else:
        stored_id, write_key = json.loads(project_file.read_text())
        assert stored_id == pid

    ticket = checked(client.post("/api/v1/stream-tickets", headers=auth))["ticket"]
    assert page.evaluate("""({pid, ticket}) => new Promise(resolve => {
        const ws = new WebSocket('wss://' + location.host + '/api/v1/logs/ws?' + new URLSearchParams({projectId: pid, ticket}));
        const timer = setTimeout(() => { ws.close(); resolve(false); }, 15000);
        ws.onmessage = event => {
            clearTimeout(timer);
            resolve(JSON.parse(event.data).type === 'connected');
            ws.close();
        };
        ws.onerror = () => resolve(false);
    })""", {"pid": pid, "ticket": ticket})
    print("Connected to live tail with a single-use ticket")
    headers = {"X-API-Key": write_key}
    message = "umbreltide-" + stage
    body = {"logs": [{"service": "fixture", "level": "info", "message": message}]}
    assert checked(shipper.post(paths[0], data=body, headers=headers))["received"] == 1
    otlp = {"resourceLogs": [{
        "resource": {"attributes": [{"key": "service.name", "value": {"stringValue": "fixture"}}]},
        "scopeLogs": [{"scope": {"name": "ci"}, "logRecords": [{
            "timeUnixNano": str(time.time_ns()), "severityNumber": 9, "severityText": "INFO",
            "body": {"stringValue": "otlp-" + stage},
        }]}],
    }]}
    result = checked(shipper.post("/v1/otlp/logs", data=otlp, headers=headers))
    assert not result.get("partialSuccess", {}).get("rejectedLogRecords")
    assert client.get("/api/v1/logs", params={"projectId": pid}, headers=headers).status == 403
    expected = {"umbreltide-install", "otlp-install", message, "otlp-" + stage}
    for _ in range(25):
        logs = checked(client.get("/api/v1/logs", params={"projectId": pid}, headers=auth))["logs"]
        if expected.issubset({entry["message"] for entry in logs}):
            break
        time.sleep(1)
    else:
        raise AssertionError("Missing native or OpenTelemetry entries")
    print("Verified ingestion, write-only scope and stored logs on", stage)
    shipper.dispose()
    browser.close()
