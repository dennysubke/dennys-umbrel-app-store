"""Exercise the packaged API and the signed browser login over Umbrel HTTPS."""
import base64
import json
import os
import secrets
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

domain, stage = sys.argv[1:]
origin = f"https://{domain}:18947"
fixture = Path(os.environ["RUNNER_TEMP"]) / "apprise"
screens = fixture / "screens"
screens.mkdir(exist_ok=True)
admin = json.loads((fixture / "credentials.json").read_text())["defaultPassword"]
if stage == "initial":
    (fixture / "client").write_text(secrets.token_hex(18))
client = (fixture / "client").read_text()


def call(path, data=None, login=("admin", admin), expected=(200, 201, 202, 204)):
    headers = {"Accept": "application/json"}
    if login:
        token = base64.b64encode(":".join(login).encode()).decode()
        headers["Authorization"] = "Basic " + token
    response = api.fetch(origin + path, method="POST" if data is not None else "GET",
                         headers=headers, data=data, max_redirects=0)
    print(path, response.status)
    assert response.status in expected, f"Unexpected response on {path}"
    return response


def check_delivery():
    sender = ("backup-job", client)
    call("/notify/server", {"body": "denied", "tag": "backup"}, login=None, expected=(401, 403))
    call("/get/server", {}, login=None, expected=(401, 403))
    state = call("/status").json()
    assert state["stateful_enabled"] and state["status"]["can_write_config"]
    if stage == "initial":
        call("/add/server", {
            "format": "text",
            "config": "backup=json://127.0.0.1:8133/backup\nother=json://127.0.0.1:8133/other\n"
        })
        call("/auth/server", {"username": sender[0], "password": client, "access": "locked"})
        call("/reminder/server", {
            "title": "Weekly backup check", "body": "Review the latest backup.", "tag": "backup",
            "when": {"tz": "Etc/UTC", "cron": "0 0 9 * * Mon"}
        })
    assert "Weekly backup check" in call("/reminder/server").text()
    assert call("/auth/server").json()["access"] == "locked"
    call("/get/server", {}, login=sender, expected=(401, 403))
    call("/notify/server", {"body": f"delivery-{stage}", "tag": "backup"}, login=sender)


def check_browser():
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1350, "height": 830}, device_scale_factor=1.5,
                            locale="en-US", color_scheme="light")
    page.set_default_timeout(15000)
    page.goto(origin + "/")
    page.locator("#id_username").fill("admin")
    page.locator("#id_password").fill(admin)
    page.locator(".browser-login-submit").click()
    page.wait_for_url(lambda url: "/login" not in url)
    print("Web login completed")
    page.goto(origin + "/cfg/home")
    page.locator('ul.tabs a[href="#config"]').click()
    editor = page.locator("#id_config")
    editor.wait_for()
    if stage == "restart":
        page.wait_for_function("document.querySelector('#id_config').value.includes('garden')")
        print("Browser configuration persisted")
        browser.close()
        return

    # These are example destinations. Only the separate loopback config receives messages.
    destinations = """backup,storage=ntfys://ntfy.example.org/backups
home,garden=gotifys://alerts.example.org/HomeSensor
team,status=jsons://hooks.example.org/operations
storage,team=ntfys://ntfy.example.org/storage
home,status=mqtt://broker.example.org/home/status
garden,weather=jsons://hooks.example.org/weather
"""
    editor.fill(destinations)
    with page.expect_response(lambda r: "/add/" in r.url and r.request.method == "POST") as saved:
        page.locator('#addconfig button[type="submit"]').click()
    assert saved.value.ok, f"Save returned {saved.value.status}"
    page.wait_for_timeout(1200)
    print("Signed in and saved configuration from the browser")

    if os.uname().machine == "x86_64":
        def capture(tab):
            page.evaluate("window.scrollTo(0,0)")
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(1000)
            page.screenshot(path=screens / f"{tab}.png", animations="disabled")

        page.goto(origin + "/cfg/home")
        for tab in ["review", "notify", "config"]:
            page.locator(f'ul.tabs a[href="#{tab}"]').click()
            page.locator("#" + tab).wait_for()
            page.wait_for_timeout(1200)
            if tab == "review":
                page.locator('#url-list .chip[data-tag-name="backup"]').first.click()
            if tab == "notify":
                page.locator("#id_title").fill("Backup complete")
                page.locator("#id_body").fill("All family photos are safely backed up.")
                page.keyboard.press("Tab")
            capture(tab)
        call("/reminder/server", {
            "title": "Check free disk space", "body": "Review storage usage.", "tag": "backup",
            "when": {"tz": "Etc/UTC", "cron": "0 30 16 * * Fri"}
        })
        page.goto(origin + "/cfg/server")
        page.locator('ul.tabs a[href="#reminders"]').click()
        page.wait_for_timeout(1500)
        capture("reminders")
        page.goto(origin + "/details")
        capture("services")
    browser.close()


with sync_playwright() as pw:
    api = pw.request.new_context()
    check_delivery()
    check_browser()
    api.dispose()
