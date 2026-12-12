"""Use the dashboard session and Fredy's own login, without contacting property sites."""
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

origin = os.environ["FREDY_ORIGIN"]
dashboard = os.getenv("FREDY_DASHBOARD")
first_run = sys.argv[1] == "install"
changed = "new-password-for-the-disposable-fredy-test"
password = Path(os.environ["FREDY_PASSWORD_FILE"]).read_text().strip() if first_run else changed
search = {
    "name": "Bremen flats",
    "provider": [{
        "id": "immoscout",
        "name": "Immoscout",
        "url": "https://www.immobilienscout24.de/Suche/de/bremen/bremen/wohnung-mieten",
        "enabled": True,
    }],
    "enabled": False,
    "notificationAdapter": [],
    "blacklist": ["Tauschwohnung"],
}

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    context = browser.new_context(locale="en-US")
    client = context.request
    if dashboard:
        for path in ("/", "/api/login/user"):
            assert client.get(origin + path, max_redirects=0).status == 302
        assert client.post(dashboard + "/trpc/user.login",
                           data={"password": "disposable-fredy-host"},
                           headers={"Origin": dashboard}).ok
    assert client.get(origin + "/api/jobs").status == 401
    assert client.post(origin + "/api/login", data={"username": "admin", "password": "admin"}).status == 401
    page = context.new_page()
    page.goto(origin + "/")
    page.locator('input[autocomplete="username"]').fill("admin")
    page.locator('input[type="password"]').fill(password)
    page.locator('input[type="password"]').press("Enter")
    page.wait_for_url("**/#/dashboard")
    expect(page.locator('input[type="password"]')).to_have_count(0)
    if first_run:
        page.get_by_text("No, thanks", exact=True).click()
        expect(page.get_by_text("Create your first job", exact=True)).to_be_visible()
    user = client.get(origin + "/api/login/user").json()
    assert user["username"] == "admin" and user["isAdmin"]
    settings = client.get(origin + "/api/admin/generalSettings").json()
    assert settings["analyticsEnabled"] is False and settings["demoMode"] is False
    if dashboard:
        assert settings["baseUrl"] == origin
    if first_run:
        assert client.post(origin + "/api/jobs", data=search).ok

    jobs = client.get(origin + "/api/jobs").json()
    assert len(jobs) == 1 and not jobs[0]["enabled"]
    assert jobs[0]["provider"][0]["url"] == search["provider"][0]["url"]
    assert jobs[0]["blacklist"] == search["blacklist"]
    page.goto(origin + "/#/jobs")
    page.reload()
    expect(page.get_by_text(search["name"], exact=True).first).to_be_visible(timeout=30000)
    if first_run:
        assert client.post(origin + "/api/admin/users", data={
            "username": "admin", "userId": user["userId"], "isAdmin": True,
            "password": changed, "password2": changed,
        }).ok
    print("Verified Fredy login, private defaults and paused search", sys.argv[1])
    browser.close()
