"""Exercise Umbrel HTTPS, both logins and pairing with an actual client."""
import os
import re
import subprocess
import sys
from playwright.sync_api import expect, sync_playwright

domain, stage = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:27990"
password, secret = sys.stdin.read().splitlines()
expect.set_options(timeout=30000)
with sync_playwright() as pw:
    guest = pw.request.new_context(base_url=origin)
    for endpoint in ["/", "/api/apps", "/api/pin", "/api/clients/list"]:
        response = guest.get(endpoint, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308, 401, 403), response.status
    assert guest.post(base + "/trpc/user.login", data={"password": password},
                      headers={"Origin": base}).ok
    assert guest.get("/api/apps", max_redirects=0).status == 401
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, storage_state=guest.storage_state(),
        http_credentials={"username": "sunshine", "password": secret, "origin": origin})
    page = context.new_page()
    page.goto("/apps", wait_until="domcontentloaded")
    expect(page.get_by_text("OpenTTD", exact=True).first).to_be_visible()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    apps = context.request.get("/api/apps").json()["apps"]
    assert [app["name"] for app in apps] == ["Desktop", "OpenTTD", "Net", "Files", "Terminal"]
    for index in range(len(apps)):
        image = context.request.get(f"/api/covers/{index}")
        assert image.ok and image.body()[:8] == b"\x89PNG\r\n\x1a\n"
    forged = context.request.post("/api/pin", headers={"Origin": "https://example.invalid"}, data={})
    assert forged.status in (400, 403)
    print("Both logins verified. All five launchers are available over HTTPS.")
    if stage == "initial":
        page.goto("/pin", wait_until="domcontentloaded")
        with subprocess.Popen([os.environ["MOON"], "pair", "-port", "27989", "127.0.0.1"],
                              stdout=subprocess.PIPE, text=True) as client:
            try:
                for line in client.stdout:
                    match = re.search(r"PIN on the target PC: (\d{4})", line)
                    if match:
                        break
                assert match
                expect(page.locator("#pairing-input")).to_have_value(re.compile(r".+"))
                page.locator("#pin-input").fill(match[1])
                page.locator("#name-input").fill("Living room")
                page.locator("#form button.btn-primary").click()
                expect(page.locator("#form .alert-success")).to_be_visible()
                assert client.wait(timeout=20) == 0
            finally:
                if client.poll() is None:
                    client.kill()
    clients = context.request.get("/api/clients/list").json()["named_certs"]
    assert len(clients) == 1 and clients[0]["name"] == "Living room"
    print("Paired client verified", stage)
    browser.close()
