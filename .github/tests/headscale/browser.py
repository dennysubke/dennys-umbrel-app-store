"""Check both login layers and render only synthetic CI accounts."""
import json
from pathlib import Path
import sys
from playwright.sync_api import expect, sync_playwright

domain, stage, tmp = sys.argv[1:]
fixture = Path(tmp)
origin = f"https://{domain}:37071"
umbrel = f"https://{domain}"
credentials = json.loads((fixture / "details.json").read_text())["credentials"]
owner = sys.stdin.readline().strip()
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, color_scheme="light", locale="en-US",
                                  viewport={"width": 1240, "height": 780}, device_scale_factor=2)
    api = context.request
    assert api.get("/admin/machines", max_redirects=0).status == 302
    assert api.post(umbrel + "/trpc/user.login", data={"password": owner},
                    headers={"Origin": umbrel}).ok
    assert api.get("/admin/machines", headers={"Remote-User": "admin"}, max_redirects=0).status == 401
    print("Both Umbrel and the app require authentication")
    context = browser.new_context(base_url=origin, storage_state=context.storage_state(),
                                  http_credentials={"username": "admin", "password": credentials["password"], "origin": origin},
                                  color_scheme="light", locale="en-US", viewport={"width": 1240, "height": 780},
                                  device_scale_factor=2)
    page = context.new_page()
    for path, target in [("machines", "home-server"), ("users", "Sam Rivera"), ("acls", "Access")]:
        response = page.goto("/admin/" + path, wait_until="domcontentloaded")
        assert response.ok, (path, response.status)
        expect(page.get_by_text(target, exact=False).first).to_be_visible(timeout=30000)
        print(f"Rendered {path} after {stage}")
        if stage == "install":
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(650)
            page.screenshot(path=fixture / "screens" / (path + ".png"), animations="disabled")
    browser.close()
