import json
import os
import secrets
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

origin = os.environ["FILESHIP_ORIGIN"]
state = Path(os.environ["FILESHIP_TEST_STATE"])
initial = json.loads((state / "credentials.json").read_text())["defaultPassword"]
fixture = state / "sharing.json"
payload = b"The harbor opens at sunrise.\n"


def require_ok(response):
    assert response.ok, f"Request {response.url} returned {response.status}"
    return response


def login(page, password):
    page.goto(origin + "/login", wait_until="networkidle")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(password)
    page.get_by_role("button", name="Log in", exact=True).click()
    expect(page).to_have_url(origin + "/dashboard", timeout=30000)
    user = require_ok(page.request.get(origin + "/api/users/@me")).json()
    assert user["username"] == "admin" and user["superAdmin"]
    return user["id"]


def run(stage):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("FILESHIP_TEST_CHROMIUM"))
        page = browser.new_page()
        guest = pw.request.new_context()
        assert guest.get(origin + "/api/files").status == 401
        if stage == "create":
            denied = guest.post(origin + "/api/auth/login", data={"username": "admin", "password": "password"})
            assert denied.status == 401
            uid = login(page, initial)
            inbox = require_ok(page.request.get(origin + "/api/users/@me/inbox")).json()
            assert inbox["folderId"] and not inbox["enabled"]
            token = require_ok(page.request.get(origin + "/api/users/@me/upload-token")).json()["token"]
            assert token.startswith("fs_")
            record = require_ok(guest.post(
                origin + "/api/files", headers={"Authorization": "Bearer " + token},
                multipart={"file": {"name": "harbor.txt", "mimeType": "text/plain", "buffer": payload}},
            )).json()
            assert record["directUrl"].startswith(origin + "/u/"), record["directUrl"]
            assert require_ok(guest.get(record["directUrl"])).body() == payload
            assert guest.get(origin + "/api/files", headers={"Authorization": "Bearer " + token}).status == 401
            password = secrets.token_hex(16)
            require_ok(page.request.patch(origin + "/api/users/" + uid, data={
                "password": password, "verificationData": {"type": "password", "data": initial},
            }))
            fixture.write_text(json.dumps({"url": record["directUrl"], "password": password, "inbox": inbox["id"], "token": token}))
        else:
            saved = json.loads(fixture.read_text())
            assert guest.post(origin + "/api/auth/login", data={"username": "admin", "password": initial}).status == 401
            login(page, saved["password"])
            assert require_ok(guest.get(saved["url"])).body() == payload
            assert require_ok(page.request.get(origin + "/api/users/@me/inbox")).json()["id"] == saved["inbox"]
            assert require_ok(page.request.get(origin + "/api/users/@me/upload-token")).json()["token"] == saved["token"]
            page.goto(origin + "/dashboard/files")
            expect(page.get_by_text("harbor.txt", exact=True).first).to_be_visible(timeout=20000)
        browser.close()
        guest.dispose()


run(sys.argv[1])
