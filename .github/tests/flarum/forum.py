"""Exercise the browser login and a discussion with its tag and reply."""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ["FLARUM_TEST_STATE"])
origin = os.environ["FLARUM_TEST_ORIGIN"]
credentials = json.loads((state / "credentials.json").read_text())
title = "Where should we meet for the next reading group?"
reply = "The window table at the library is available on Saturday."

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(base_url=origin)
    page.goto("/")
    page.get_by_role("button", name="Log In", exact=True).click()
    modal = page.locator(".LogInModal")
    modal.locator("[name=identification]").fill(credentials["defaultUsername"])
    modal.locator("[name=password]").fill(credentials["defaultPassword"])
    modal.locator("button[type=submit]").click()
    expect(page.locator(".SessionDropdown")).to_contain_text("admin")

    client = page.request
    login = client.post("/api/token", data={"identification": "admin", "password": credentials["defaultPassword"]})
    assert login.ok, login.status
    headers = {"Authorization": "Token " + login.json()["token"]}

    def create(kind, attributes, relationships):
        data = {"type": kind, "attributes": attributes, "relationships": relationships}
        response = client.post("/api/" + kind, headers=headers, data={"data": data})
        assert response.status == 201, (response.status, response.text()[:400])
        return response.json()["data"]["id"]

    if sys.argv[1] == "create":
        tags = client.get("/api/tags", headers=headers).json()["data"]
        tag_id = next(tag["id"] for tag in tags if tag["attributes"]["slug"] == "general")
        discussion = create("discussions", {"title": title, "content": "Please suggest a spot for Saturday."},
                            {"tags": {"data": [{"type": "tags", "id": tag_id}]}})
        create("posts", {"content": reply}, {"discussion": {"data": {"type": "discussions", "id": discussion}}})
        (state / "discussion").write_text(discussion)

    page.goto("/d/" + (state / "discussion").read_text())
    expect(page.get_by_role("heading", name=title)).to_be_visible()
    expect(page.locator(".Post-body").filter(has_text=reply)).to_be_visible()
    expect(page.locator(".DiscussionHero .TagLabel").filter(has_text="General")).to_be_visible()
    browser.close()
