"""Verify the Umbrel gateway, first launch and a local workflow without printers."""

import sys

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
origin = f"https://{domain}:7913"
dashboard = f"https://{domain}"
expect.set_options(timeout=30000)


def api(path, body=None):
    url = "/api/v1/" + path
    response = client.get(url) if body is None else client.post(
        url, data=body, headers={"Origin": origin}
    )
    assert response.ok, (path, response.status)
    return response.json()


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 900})
    client = context.request
    for route in ["/", "/api/v1/auth/status", "/api/v1/printers/", "/api/v1/projects/"]:
        assert client.get(route, max_redirects=0).status == 302, route
    assert client.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read().strip()},
                       headers={"Origin": dashboard}).ok
    assert client.get("/health").json()["status"] == "healthy"
    assert api("auth/status")["requires_setup"] == (phase == "install")
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if phase == "install":
        # Choose single-user mode inside the authenticated Umbrel session.
        page.get_by_role("button", name="Complete Setup").click()
    add = page.get_by_role("button", name="Add Printer").first
    expect(add).to_be_visible()
    assert not api("auth/status")["requires_setup"]
    assert api("printers/") == []
    assert page.evaluate("""() => new Promise(resolve => {
        const ws = new WebSocket('/api/v1/ws');
        const timer = setTimeout(() => { ws.close(); resolve(false) }, 10000);
        ws.onopen = () => ws.send(JSON.stringify({type: 'ping'}));
        ws.onmessage = event => {
            if (JSON.parse(event.data).type === 'pong') {
                clearTimeout(timer);
                resolve(true);
                ws.close();
            }
        };
        ws.onerror = () => resolve(false);
    })""")
    if phase == "install":
        add.click()
        for field in ("IP Address / Hostname", "Serial Number", "Access Code"):
            expect(page.get_by_text(field, exact=True).first).to_be_visible()
        api("projects/", {"name": "Desk organizer", "target_count": 6})
        api("inventory/spools", {"brand": "Bambu Lab", "material": "PLA", "weight_used": 285})
    elif phase == "settings":
        api("library/folders/external", {"name": "Models", "external_path": "/models", "readonly": True})
    if phase != "install":
        folder, = api("library/folders/")
        assert folder["external_readonly"] and folder["external_path"] == "/models"
    project, = api("projects/")
    spool, = api("inventory/spools")
    assert project["target_count"] == 6 and spool["weight_used"] == 285
    page.goto("/projects", wait_until="domcontentloaded")
    expect(page.get_by_text("Desk organizer", exact=True).first).to_be_visible()
    page.goto("/inventory", wait_until="domcontentloaded")
    expect(page.get_by_text("715g", exact=True).first).to_be_visible()
    print("Verified setup, live WebSocket, project and filament after", phase)
    browser.close()
