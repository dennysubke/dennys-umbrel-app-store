"""Exercise the editor and carry only the diagram database across browser processes."""
import json
import re
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    path = fixture / "diagram-path"
    title = "Harbour inventory"
    if phase == "install":
        page.goto("/")
        page.get_by_text(re.compile("^PostgreSQL$", re.I)).first.click()
        page.get_by_role("button", name="Empty database", exact=True).click()
        page.wait_for_url("**/diagrams/**")
        page.locator("h1:visible").first.dblclick()
        editor = page.locator('input[class*="max-w-[300px]"]:visible')
        editor.fill(title)
        editor.press("Enter")
        expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()
        path.write_text(urlsplit(page.url).path)
        for _ in range(25):
            origins = page.context.storage_state(indexed_db=True)["origins"]
            origin = page.evaluate("location.origin")
            databases = [db for entry in origins if entry["origin"] == origin
                         for db in entry.get("indexedDB", [])
                         if any(s["name"] == "diagrams" and title in json.dumps(s["records"])
                                for s in db["stores"])]
            if databases:
                break
            page.wait_for_timeout(200)
        assert len(databases) == 1
        state = {"cookies": [], "origins": [{"origin": origin, "localStorage": [], "indexedDB": databases}]}
        (fixture / "indexeddb").write_text(json.dumps(state))
        page.reload()
    else:
        assert path.read_text().startswith("/diagrams/")
        page.goto(path.read_text())
    expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible(timeout=30000)
    print(f"{phase}: ChartDB diagram in browser storage verified")
