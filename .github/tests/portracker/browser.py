"""Check the front door, real host mappings and SQLite via Umbrel HTTPS."""
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28418"
owner = sys.stdin.readline().strip()
headers = {"Origin": origin}
expect.set_options(timeout=45000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1500, "height": 940})
    api = context.request
    for target in ("/", "/api/servers/local/scan", "/api/settings"):
        response = api.get(target, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], target
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Portracker").click()
        page.wait_for_url(origin + "/")
    assert urlsplit(page.url).scheme == "https"
    expect(page).to_have_title("portracker")
    expect(page.get_by_role("button", name="Generate port")).to_be_visible()
    expect(page.get_by_text("test-photos", exact=True).first).to_be_visible()
    data = api.get("/api/servers/local/scan").json()
    assert data["platform"] == "docker" and "not-for-dashboard" not in str(data)
    ports = data["ports"]
    print(phase, "discovered", len(ports), "ports")
    assert any(p["source"] == "system" and p["host_port"] == 28418 for p in ports), "Missing Umbrel listener"
    mapped = next(p for p in ports if p["owner"] == "test-photos" and p["host_port"] == 23456)
    assert mapped["host_ip"] == "127.0.0.1" and not mapped["internal"]
    assert any(p["owner"] == "test-photos" and p["internal"] and p["host_port"] == 23455 for p in ports)
    details = api.get("/api/containers/" + mapped["container_id"] + "/details")
    assert details.ok and "not-for-dashboard" not in details.text()
    suggestion = api.post("/api/servers/local/generate-port", headers=headers).json()["port"]
    assert 30000 <= suggestion <= 60999 and suggestion not in {p["host_port"] for p in ports}
    if phase == "install":
        note = {key: mapped[key] for key in ("host_ip", "host_port", "protocol", "container_id", "internal")}
        note.update(server_id="local", note="Photo archive")
        result = api.post("/api/notes", data=note, headers=headers)
        assert result.ok and result.json()["success"], result.status
    else:
        assert mapped["note"] == "Photo archive"
    browser.close()
