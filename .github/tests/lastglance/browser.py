"""Use an isolated Chromium profile to verify lastGLANCE through Umbrel."""
import json
import os
from pathlib import Path
import sys
from playwright.sync_api import expect, sync_playwright

domain, phase, fixture = sys.argv[1:]
local = domain == "localhost"
dashboard = f"https://{domain}"
origin = "http://127.0.0.1:18278" if local else dashboard + ":18278"
expect.set_options(timeout=20000)

with sync_playwright() as pw:
    context = pw.chromium.launch_persistent_context(
        Path(fixture) / "profile", executable_path=os.environ.get("TEST_CHROME") if local else None,
        base_url=origin, viewport={"width": 1360, "height": 920}, locale="en-US",
    )
    client = context.request
    if not local:
        context.clear_cookies()
        for path in ("/", "/api/webdav-proxy/"):
            assert client.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
        assert client.post(dashboard + "/trpc/user.login",
                           data={"password": sys.stdin.read()}, headers={"Origin": dashboard}).ok

    assert client.get("/manifest.json").json()["name"] == "lastGLANCE"
    assert "no-store" in client.get("/sw.js").headers["cache-control"]
    proxy = client.get("/api/webdav-proxy/", params={"url": "https://127.0.0.1/"})
    assert proxy.status == 400 and proxy.headers.get("x-webdav-proxy") == "lastglance"
    assert "Private/reserved" in proxy.text()
    errors = []
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("/")
    assert page.evaluate("window.isSecureContext")

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    if phase == "install":
        click("Get Started")
        click("Quick-log Vacuum")
        page.get_by_role("tab", name="People").click()
        click("Add person")
        page.get_by_role("textbox").first.fill("Sample Friend")
        click("Add")
    else:
        page.get_by_role("tab", name="People").click()
    expect(page.get_by_text("Sample Friend", exact=True).first).to_be_visible()
    page.get_by_role("tab", name="Chores").click()
    click("Journal")
    expect(page.get_by_text("1 entry", exact=True)).to_be_visible()
    with page.expect_download() as csv:
        click("Export CSV")
    assert "Vacuum,Home" in csv.value.path().read_text()
    click("Close journal")
    click("Settings")
    click("Backup & Restore")
    with page.expect_download() as backup:
        page.get_by_text("Export backup", exact=True).click()
    data = json.loads(backup.value.path().read_bytes())
    assert len(data["completionEvents"]) == 1
    assert data["people"]["people"][0]["name"] == "Sample Friend"
    assert not errors, errors
    context.close()
    print(f"Verified after {phase}: app, proxy policy, chores, People and exports.")
