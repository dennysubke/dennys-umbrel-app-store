"""Check both login layers and render only synthetic CI accounts."""
import json
import os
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
    page.on("pageerror", lambda err: print("Browser script error", err.name))
    page.on("response", lambda r: print("Unexpected response", r.request.resource_type, r.status)
            if r.status >= 400 else None)

    def open_form(path, label):
        page.goto(path, wait_until="load")
        # React Router sends HTML before the client attaches event handlers.
        page.wait_for_function("""label => [...document.querySelectorAll('button')].some(
            node => node.innerText.trim() === label && Object.keys(node).some(
                key => key.startsWith('__reactProps$')
            )
        )""", arg=label)
        page.get_by_role("button", name=label, exact=True).first.click()

    for path, target in [("machines", "home-server"), ("users", "Sam Rivera"), ("acls", "Access")]:
        response = page.goto("/admin/" + path, wait_until="domcontentloaded")
        assert response.ok, (path, response.status)
        expect(page.get_by_text(target, exact=False).first).to_be_visible(timeout=30000)
        print(f"Rendered {path} after {stage}")
        if stage == "install":
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(650)
            page.screenshot(path=fixture / "screens" / (path + ".png"), animations="disabled")
    if stage == "install":
        # Exercise the actual browser forms. No credentials or generated
        # keys are captured in the gallery or written to the workflow log.
        open_form("/admin/users", "Add user")
        page.locator('input[name="username"]').fill("jamie")
        page.locator('input[name="display_name"]').fill("Jamie Parker")
        page.get_by_role("button", name="Confirm").focus()
        page.wait_for_timeout(500)
        page.screenshot(path=fixture / "screens" / "new-user.png", animations="disabled")
        page.get_by_role("button", name="Confirm").click()
        expect(page.get_by_text("Jamie Parker", exact=True).first).to_be_visible(timeout=20000)
    if stage in ("install", "custom", "reset"):
        open_form("/admin/machines", "Add Device")
        page.get_by_text("Generate Pre-auth Key", exact=True).first.click()
        page.get_by_role("button", name="Create pre-auth key").click()
        expect(page.get_by_text("Generate auth key", exact=True).first).to_be_visible()
        page.wait_for_timeout(500)
        page.screenshot(path=fixture / "screens" / "enroll.png", animations="disabled")
        page.get_by_role("button", name="Confirm").click()
        expect(page.get_by_text("Pre-auth key created", exact=True).first).to_be_visible(timeout=20000)
        key = page.locator("code").filter(has_text="hskey-auth-").all_text_contents()
        token = next(value for value in key if value.startswith("hskey-auth-"))
        expected = "tailscale up --login-server=" + os.environ["EXPECTED_CONTROL"] + " "
        assert any(line.startswith(expected) and token in line for line in key)
        if stage == "install":
            (fixture / "travel-laptop.auth").write_text(token)
        print("Verified the exact server URL in a one-time enrollment command after " + stage)
    browser.close()
