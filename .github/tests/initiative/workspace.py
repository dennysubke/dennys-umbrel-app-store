"""Exercise the HTTPS entry point, browser session, upload storage and live updates."""
import json
import os
import secrets
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ["INITIATIVE_TEST_STATE"])
origin = os.environ["INITIATIVE_ORIGIN"]
api = origin + "/api/v1"
creating = sys.argv[1] == "create"
email = "planner@example.com"
task_title = "Print the tide tables"
attachment = b"Harbor crew briefing\nHigh tide at the east quay.\n"
if creating:
    (state / "password").write_text(secrets.token_hex(22))
password = (state / "password").read_text()


def checked(response, status):
    assert response.status == status, (response.url, response.status)
    return response.json()


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(locale="en-US")
    page.set_default_timeout(60000)
    page.goto(origin)
    page.locator('a[href^="/login"]:visible').first.click()
    client = page.request
    assert checked(client.get(api + "/auth/bootstrap"), 200)["has_users"] is (not creating)
    if creating:
        page.locator("#register-username").fill("harborplanner")
        page.locator("input[autocomplete=new-password]").nth(1).fill(password)
    page.locator('input[type="email"]').fill(email)
    page.locator('input[type="password"]').first.fill(password)
    with page.expect_response(lambda r: r.url == api + "/auth/token" and r.request.method == "POST") as signing_in:
        page.locator('form button[type="submit"]').click()
    assert signing_in.value.ok
    session = next(c for c in page.context.cookies() if c["name"] == "session_token")
    assert session["httpOnly"] and session["secure"]
    assert checked(client.get(api + "/me"), 200)["role"] == "owner"
    headers = {"Origin": origin}
    if creating:
        community = checked(client.post(api + "/communities/", headers=headers, data={"name": "Harbor crew"}), 201)
        team = api + f"/c/{community['id']}"
        initiative = checked(client.post(team + "/initiatives/", headers=headers, data={"name": "Harbor open day"}), 201)
        project = checked(client.post(team + "/projects/", headers=headers, data={
            "name": "Dockside welcome", "initiative_id": initiative["id"],
        }), 201)
        task = checked(client.post(team + "/tasks/", headers=headers, data={
            "title": task_title, "project_id": project["id"],
        }), 201)
        uploaded = checked(client.post(team + "/files/upload", headers=headers, multipart={
            "name": "Crew briefing", "initiative_id": str(initiative["id"]),
            "file": {"name": "briefing.txt", "mimeType": "text/plain", "buffer": attachment},
        }), 201)
        (state / "workspace.json").write_text(json.dumps({
            "community": community["id"], "initiative": initiative["id"], "project": project["id"],
            "task": task["id"], "file": uploaded["id"],
        }))
    ids = json.loads((state / "workspace.json").read_text())
    team = api + f"/c/{ids['community']}"
    assert checked(client.get(team + f"/tasks/{ids['task']}"), 200)["title"] == task_title
    download = client.get(team + f"/files/{ids['file']}/download")
    assert download.ok and download.body() == attachment
    page.goto(origin + f"/c/{ids['community']}/i/{ids['initiative']}/projects/{ids['project']}")
    if creating:
        page.get_by_role("button", name="Date of birth").click()
        date_input = page.get_by_role("textbox", name="Type or pick a date")
        date_input.fill("1990-06-15")
        date_input.press("Enter")
        page.keyboard.press("Escape")
        with page.expect_response(lambda r: r.url == api + "/me/age-confirmation" and r.request.method == "POST") as answer:
            page.get_by_role("button", name="Continue", exact=True).click()
        assert answer.value.ok
    expect(page.get_by_text(task_title, exact=True).first).to_be_visible(timeout=60000)
    if creating:
        # A heartbeat arrives only after the server has authenticated the WebSocket.
        page.evaluate("""() => new Promise((resolve, reject) => {
          const ws = new WebSocket(`wss://${location.host}/api/v1/notifications/stream`);
          const timer = setTimeout(() => { ws.close(); reject(Error('Missing heartbeat')); }, 50000);
          ws.onopen = () => ws.send(JSON.stringify({token: null}));
          ws.onmessage = ({data}) => {
            if (JSON.parse(data).heartbeat) { clearTimeout(timer); resolve(true); ws.close(); }
          };
          ws.onclose = ({code}) => { clearTimeout(timer); reject(Error(`WebSocket closed: ${code}`)); };
        })""")
    with page.expect_response(lambda r: r.url == api + "/me" and r.status == 200):
        page.goto(origin)
    assert "/login" not in page.url and "/welcome" not in page.url
    browser.close()
