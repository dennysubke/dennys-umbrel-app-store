"""Verify the first calendar and its stored entries through Umbrel's HTTPS gateway."""
import os
import sys
from datetime import datetime, timezone
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


CALENDAR = "Umbrel calendar"
EVENT = "Umbrel planning session"
TASK = "Umbrel review notes"
ATTACHMENT = b"Calendar meeting notes\n"


def create_calendar(page, origin):
    page.get_by_text("Add your first integration", exact=True).click()
    page.locator("button.type").filter(has_text="Calendars stored in Mitra itself").click()
    page.get_by_role("textbox", name="Calendar name", exact=True).fill(CALENDAR)
    page.get_by_role("button", name="Save", exact=True).click()
    expect(page.get_by_text(CALENDAR, exact=True).first).to_be_visible()

    api = page.request
    upload = api.post(origin + "/api/files", data=ATTACHMENT, headers={
        "Content-Type": "text/plain", "Content-Disposition": 'attachment; filename="notes.txt"'
    })
    assert upload.ok, (upload.status, upload.text())
    day = datetime.now(timezone.utc).date().isoformat()
    event = api.post(origin + "/api/entries", data={
        "@type": "EntryPatch", "type": "event", "heading": EVENT,
        "start": day + "T11:00:00Z", "end": day + "T12:00:00Z", "files": [upload.json()]
    })
    assert event.status == 201, event.text()
    task = api.post(origin + "/api/entries", data={"type": "task", "heading": TASK})
    assert task.status == 201, task.text()


def check_calendar(page, origin):
    page.reload()
    expect(page.get_by_text(CALENDAR, exact=True).first).to_be_visible()
    expect(page.get_by_text(EVENT, exact=True).first).to_be_visible(timeout=20000)
    found = page.request.get(origin + "/api/entries/search", params={"query": "Umbrel"})
    assert found.ok, found.status
    entries = {item["heading"]: item for item in found.json()}
    assert entries[TASK]["type"] == "task" and not entries[TASK].get("start")
    event = entries[EVENT]
    assert event["type"] == "event" and event["sourceId"] == entries[TASK]["sourceId"]
    detail = page.request.get(origin + "/api/entries/" + event["id"])
    detail_json = detail.json()
    attachment, = detail_json["files"]
    assert attachment["name"] == "notes.txt"
    download = page.request.get(origin + "/api/files/" + attachment["id"] + "/notes.txt")
    assert download.ok and download.body() == ATTACHMENT


def main():
    phase = sys.argv[1]
    assert phase in {"create", "reopen"}
    origin = os.environ["MITRA_ORIGIN"]
    dashboard = "https://" + urlsplit(origin).hostname
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(locale="en-US", timezone_id="UTC", viewport={"width": 1440, "height": 1000})
        rejected = context.request.get(origin + "/api/integrations", max_redirects=0)
        assert rejected.status in {302, 303, 307, 308, 401, 403}, rejected.status
        login = context.request.post(dashboard + "/trpc/user.login",
                                     data={"password": "disposable-mitra-host"}, headers={"Origin": dashboard})
        assert login.ok, login.status
        page = context.new_page()
        page.goto(origin)
        assert page.evaluate("window.isSecureContext")
        if phase == "create":
            create_calendar(page, origin)
        check_calendar(page, origin)
        print(f"Passed {phase} with Umbrel sign-in, a calendar, an event, a task and the original attachment.")
        browser.close()


if __name__ == "__main__":
    main()
