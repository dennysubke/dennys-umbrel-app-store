import json
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

origin = os.environ["BOXBOX_TEST_ORIGIN"]
state = Path(os.environ["BOXBOX_TEST_STATE"])
stage = sys.argv[1]
original = b"The atlas is ready for review.\n"
edited = "The atlas is ready for publication.\n"


def check(response):
    assert response.ok, f"BoxBox returned HTTP {response.status}"
    return response


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("BOXBOX_TEST_CHROMIUM"))
    session_file = state / "session.json"
    context = browser.new_context(storage_state=session_file if stage == "reopen" else None)
    page = context.new_page()
    guest = browser.new_context()
    api = origin + "/api/v1"
    assert guest.request.get(api + "/files").status == 401
    if stage == "reopen":
        with page.expect_response(lambda r: r.url == api + "/auth/refresh" and r.request.method == "POST") as response:
            page.goto(origin + "/browse?path=BoxBox")
    else:
        page.goto(origin + "/login")
        page.get_by_placeholder("Username").fill("admin")
        page.get_by_placeholder("Password").fill((state / "password").read_text().strip())
        with page.expect_response(lambda r: r.url == api + "/auth/login") as response:
            page.get_by_role("button", name="Sign in").click()
        expect(page).to_have_url(origin + "/browse")
    token = check(response.value).json()["accessToken"]
    headers = {"Authorization": "Bearer " + token}
    roots = check(page.request.get(api + "/files", headers=headers)).json()["roots"]
    assert [(item["name"], item["readOnly"]) for item in roots] == [("BoxBox", False)]
    if stage != "reopen":
        page.goto(origin + "/browse?path=BoxBox")
    if stage in ("create", "remap"):
        filename = "field-notes.txt" if stage == "create" else "second-drive.txt"
        if stage == "remap":
            listing = check(page.request.get(api + "/files/list/BoxBox", headers=headers)).json()
            assert not any(item["name"] == "field-notes.txt" for item in listing["items"])
        with page.expect_response(lambda r: r.request.method == "POST" and r.url == api + "/stream/upload/BoxBox/" + filename) as upload:
            page.locator('input[type=file][multiple]:not([webkitdirectory])').set_input_files({
                "name": filename, "mimeType": "text/plain", "buffer": original,
            })
        assert upload.value.status == 201
        expect(page.get_by_text(filename, exact=True).first).to_be_visible(timeout=30000)
        assert check(page.request.get(api + "/stream/download/BoxBox/" + filename, headers=headers)).body() == original
    if stage == "create":
        file_path = "BoxBox/field-notes.txt"
        check(page.request.patch(api + "/files/" + file_path, headers=headers, data={"content": edited}))
        share = check(page.request.post(api + "/shares", headers=headers, data={"path": file_path, "expiresInSeconds": 3600})).json()
        assert share["url"] == "/s/" + share["token"] and share["expiresAt"]
        (state / "share.json").write_text(json.dumps(share))
        context.storage_state(path=session_file)
    if stage in ("create", "reopen"):
        share = json.loads((state / "share.json").read_text())
        public = api + "/share/" + share["token"]
        recipient = guest.new_page()
        recipient.goto(origin + share["url"])
        expect(recipient.get_by_text("field-notes.txt", exact=True).first).to_be_visible(timeout=20000)
        assert check(guest.request.get(public + "/download")).text() == edited
        if stage == "reopen":
            check(page.request.delete(api + "/shares/" + share["id"], headers=headers))
            assert guest.request.get(public + "/download").status in (404, 410)
    browser.close()
