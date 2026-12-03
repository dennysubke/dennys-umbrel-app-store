"""Exercise the browser, the background extraction worker and both persistent volumes."""
import json
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

origin = os.environ["OPEN_NOTEBOOK_URL"]
password = os.environ["OPEN_NOTEBOOK_PASSWORD"]
headers = {"Authorization": f"Bearer {password}"}
name = "Salt marsh survey"
observation = "Tide reached the boardwalk at 10:30."
source_file = b"Transect three contains sea lavender and glasswort.\n"
ids_file = Path(os.environ["RUNNER_TEMP"]) / "open-notebook-records.json"

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(locale="en-US")
    page.set_default_timeout(45_000)
    api = page.request
    assert api.get(origin + "/config").json()["apiUrl"] == "/api"
    assert api.get(origin + "/api/auth/status").json()["auth_enabled"]
    assert api.get(origin + "/api/notebooks").status == 401
    page.goto(origin)
    page.locator('input[type="password"]').fill(password)
    page.locator('form button[type="submit"]').click()
    page.wait_for_url("**/notebooks")

    if sys.argv[1] == "create":
        page.get_by_role("button", name="New Notebook", exact=True).first.click()
        page.locator("#notebook-name").fill(name)
        with page.expect_response(lambda r: r.url == origin + "/api/notebooks" and r.request.method == "POST") as created:
            page.locator('[role="dialog"] button[type="submit"]').click()
        assert created.value.ok, created.value.status
        notebook_id = created.value.json()["id"]
        note = api.post(origin + "/api/notes", headers=headers, data={
            "notebook_id": notebook_id, "title": "Tide gauge", "content": observation, "note_type": "human",
        })
        assert note.ok, note.status
        source = api.post(origin + "/api/sources", headers=headers, multipart={
            "type": "upload", "notebooks": json.dumps([notebook_id]), "title": "Transect three",
            "async_processing": "true", "embed": "false",
            "file": {"name": "transect.txt", "mimeType": "text/plain", "buffer": source_file},
        })
        assert source.ok, source.status
        ids = {"notebook": notebook_id, "source": source.json()["id"], "note": note.json()["id"]}
        ids_file.write_text(json.dumps(ids))
    else:
        ids = json.loads(ids_file.read_text())

    expect(page.get_by_text(name, exact=True).first).to_be_visible(timeout=45_000)
    notes = api.get(origin + "/api/notes", headers=headers, params={"notebook_id": ids["notebook"]}).json()
    assert any(note["id"] == ids["note"] for note in notes)
    note = api.get(origin + "/api/notes/" + ids["note"], headers=headers)
    assert note.ok and note.json()["content"] == observation
    source_url = origin + "/api/sources/" + ids["source"]
    for _ in range(60):
        source = api.get(source_url, headers=headers).json()
        if source_file.decode().strip() in (source.get("full_text") or ""):
            break
        time.sleep(2)
    else:
        raise AssertionError(f'Worker did not extract the uploaded text (status {source.get("status")})')
    assert ids["notebook"] in source["notebooks"]
    assert api.get(source_url + "/download", headers=headers).body() == source_file
    browser.close()
