"""Verify the owner flow and persistent planner data on a disposable Umbrel."""
from datetime import datetime, timedelta, timezone
import sys

from playwright.sync_api import expect, sync_playwright

dashboard = f"https://{sys.argv[1]}"
origin = f"{dashboard}:8967"
first_run = sys.argv[2] == "install"
owner = {"email": "mira@example.org", "password": "Temporary-Kagelin-Test-31"}
task = "Book the rehearsal room"
habit = "Practice piano"
event = "Choir rehearsal"
base = "/api/v1/"


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    api = context.request
    for path in ("/", base + "capabilities", base + "tasks"):
        assert api.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403), path
    assert api.post(dashboard + "/trpc/user.login",
                    data={"password": "disposable-kagelin-host"},
                    headers={"Origin": dashboard}).ok
    assert api.get("/healthz").json()["ok"]
    info = api.get(base + "capabilities").json()
    assert info["mode"] == "self-hosted" and info["version"] == "1.57.0"
    assert info["requestIsHttps"] and info["setupComplete"] != first_run
    assert not info["resetPasswordEnvActive"]
    assert api.get(base + "tasks").status == 401

    page = context.new_page()
    page.set_default_timeout(30000)
    page.goto("/")
    label = "Create owner account" if first_run else "Sign in"
    submit = page.get_by_role("button", name=label, exact=True)
    expect(submit).to_be_visible(timeout=30000)
    page.locator('input[type=email]').fill(owner["email"])
    page.locator('input[type=password]').fill(owner["password"])
    submit.click()
    expect(page.get_by_role("link", name="All Tasks", exact=True)).to_be_visible(timeout=30000)
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    cookie = next(c for c in context.cookies() if c["name"] == "kagelin_session")
    assert cookie["httpOnly"] and cookie["secure"]
    assert api.get(base + "auth/session").json()["session"]["user"]["email"] == owner["email"]

    def post(path, payload, status=201):
        response = api.post(base + path, data=payload, headers={"Origin": origin})
        assert response.status == status, (path, response.status)
        return response.json()

    assert post("auth/setup", owner, 403)["error"]["code"] == "REGISTRATION_CLOSED"
    if first_run:
        inbox = api.get(base + "projects/inbox").json()["data"]
        post("tasks", {"content": task, "project_id": inbox["id"], "priority": 2})
        routine = post("habits", {"name": habit, "icon": "Music", "frequency_days": 1})
        today = datetime.now(timezone.utc).date()
        post("habits/entry", {"habitId": routine["data"]["id"], "state": "done",
                              "date": today.isoformat()}, 200)
        # Backup restores and rest seasons both use a batch upsert. Exercise
        # inserting and then updating two entries alongside a normal check-in.
        entries = [{"habit_id": routine["data"]["id"], "date": (today - timedelta(days=d)).isoformat(),
                    "value": -3} for d in (1, 2)]
        post("habit-entries", {"mode": "upsert", "inputs": entries}, 200)
        post("habit-entries", {"mode": "upsert", "inputs": [{**e, "value": 1} for e in entries]}, 200)
        post("events", {"title": event, "start_time": "2027-01-15T17:00:00.000Z",
                        "end_time": "2027-01-15T18:00:00.000Z"})

    def rows(path):
        result = api.get(base + path)
        assert result.ok, (path, result.status)
        return result.json()["data"]

    assert [t["content"] for t in rows("tasks")] == [task]
    assert [h["name"] for h in rows("habits")] == [habit]
    assert [e["value"] for e in rows("habit-entries")] == [1, 1, 1]
    assert [e["title"] for e in rows("events")] == [event]
    # Read from a fresh browser profile so the first tab's offline cache
    # cannot mask or replace data that was written through the API.
    reader = browser.new_context(locale="en-US", base_url=origin)
    reader.add_cookies(context.cookies())
    page = reader.new_page()
    page.goto("/habits")
    expect(page.get_by_text(habit, exact=True).first).to_be_visible(timeout=30000)
    browser.close()
