"""Install a private board on a disposable Umbrel and reopen it after a restart."""
import base64
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

dashboard = f"https://{sys.argv[1]}"
origin = f"{dashboard}:8963"
install = sys.argv[2] == "install"
state = Path(os.environ["RUNNER_TEMP"]) / "wekan" / "board.json"
account = {"username": "festival", "password": "Harbor-Disposable-Board-42!"}
title = "Check the stage lighting"
note = b"Sound check at 10:30"


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    api = context.request
    for path in ("/", "/sign-up", "/api/boards"):
        assert api.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403), path
    assert api.post(dashboard + "/trpc/user.login",
                    data={"password": "disposable-wekan-host"},
                    headers={"Origin": dashboard}).ok
    assert api.get("/healthz").status == 200
    page = context.new_page()
    page.set_default_timeout(60000)
    if install:
        page.goto("/sign-up")
        expect(page.locator("#at-field-username")).to_be_visible(timeout=60000)
        response = api.post("/users/register", data={**account, "email": "festival@example.org"})
    else:
        response = api.post("/users/login", data=account)
    assert response.ok, response.status
    login = response.json()
    user = login["id"]
    headers = {"Authorization": "Bearer " + login["token"], "Origin": origin}

    def call(endpoint, data=None):
        response = api.fetch("/api/" + endpoint, method="POST" if data else "GET",
                             headers=headers, data=data)
        assert response.ok, (endpoint, response.status)
        return response.json()

    assert call("users/" + user)["isAdmin"]
    if install:
        board = call("boards", {"title": "Harbor Festival", "owner": user, "permission": "private"})
        prefix = "boards/" + board["_id"]
        lane = board["defaultSwimlaneId"]
        column = call(prefix + "/lists", {"title": "In progress"})["_id"]
        card = call(prefix + "/lists/" + column + "/cards", {
            "title": title, "description": "Rehearsal", "authorId": user, "swimlaneId": lane,
        })["_id"]
        upload = call("attachment/upload", {
            "boardId": board["_id"], "swimlaneId": lane, "listId": column, "cardId": card,
            "fileName": "schedule.txt", "fileType": "text/plain",
            "fileData": base64.b64encode(note).decode(),
        })
        assert upload["success"]
        state.write_text(json.dumps([prefix, card, upload["attachmentId"]]))
    prefix, card, attachment = json.loads(state.read_text())
    assert call(prefix)["permission"] == "private"
    assert any(c["_id"] == card and c["title"] == title for c in call(prefix + "/cards"))
    download = api.get("/api/attachment/download/" + attachment + "?raw=1", headers=headers)
    assert download.ok and download.body() == note

    page.goto("/sign-in")
    page.locator("#at-field-username_and_email").fill(account["username"])
    page.locator("#at-field-password").fill(account["password"])
    page.locator("#at-btn").click()
    page.locator('a[href*="/b/"]').filter(has_text="Harbor Festival").first.click()
    expect(page.get_by_text(title, exact=False).first).to_be_visible(timeout=60000)
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    assert page.evaluate("Meteor.status().connected")
    browser.close()
