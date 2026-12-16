"""Exercise a real Zerobyte repository through the Umbrel HTTPS route."""
import sys
import time

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
origin = f"https://{domain}:4097"
owner_password, app_password = sys.stdin.read().split()
source, destination, restore = "/source", "/backups", "/restore"
expect.set_options(timeout=30000)


def api(path, body=None):
    status, result = page.evaluate("""
        async ([path, body]) => {
            const response = await fetch('/api/v1/' + path, body === null ? {} : {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(body)
            })
            return [response.status, await response.json()]
        }""", [path, body])
    assert 200 <= status < 300, (path, status)
    return result


def visit(path):
    page.goto(path, wait_until="domcontentloaded")
    page.wait_for_function("() => document.body?.dataset.appReady === 'true'")


def field(name, value):
    page.get_by_role("textbox", name=name, exact=True).fill(value)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", accept_downloads=True)
    client = context.request
    for route in ["/", "/api/healthcheck"]:
        assert client.get(route, max_redirects=0).status == 302, route
    assert client.post(f"https://{domain}/trpc/user.login", data={"password": owner_password},
                       headers={"Origin": f"https://{domain}"}).ok
    assert client.get("/api/healthcheck").json()["status"] == "ok"
    page = context.new_page()
    visit("/")
    assert page.evaluate("window.isSecureContext")
    if phase == "install":
        expect(page).to_have_url(origin + "/onboarding")
        field("Email", "owner@example.com")
        field("Username", "owner")
        field("Password", app_password)
        field("Confirm Password", app_password)
        page.get_by_role("button", name="Create admin user").click()
        field("Confirm Your Password", app_password)
        with page.expect_download() as downloaded:
            page.get_by_role("button", name="Download Recovery Key").click()
        key = downloaded.value
        assert key.suggested_filename == "restic.pass" and key.path().stat().st_size == 64
        print("Created the owner and downloaded the recovery key")
        visit("/volumes")
        volume = api("volumes", {"name": "Documents", "sourceKind": "managed",
                                 "config": {"backend": "directory", "path": source}})
        repo = api("repositories", {"name": "Archive", "config": {
            "backend": "local", "path": destination}})["repository"]
        job = api("backups", {"name": "Daily documents", "volumeId": volume["shortId"],
                               "repositoryId": repo["shortId"], "enabled": True,
                               "cronExpression": "23 4 * * *"})
        api("backups/" + job["shortId"] + "/run", {})
        for _ in range(60):
            if api("repositories/" + repo["shortId"] + "/snapshots"):
                break
            time.sleep(2)
        else:
            raise TimeoutError("Zerobyte did not create a snapshot")
        visit("/backups")
        expect(page.get_by_text("Daily documents", exact=True).first).to_be_visible()
        print("Verified the backup job and its snapshot")
    else:
        field("Username", "owner")
        field("Password", app_password)
        page.get_by_role("button", name="Login", exact=True).click()
        expect(page).to_have_url(origin + "/volumes")
        expect(page.get_by_text("Documents", exact=True).first).to_be_visible()
        jobs = api("backups")
        assert len(jobs) == 1 and jobs[0]["name"] == "Daily documents"
        repo = api("repositories")[0]
        path = "repositories/" + repo["shortId"]
        snapshot = api(path + "/snapshots")[0]
        assert api(path + "/restore", {"snapshotId": snapshot["short_id"], "targetPath": restore})["status"] == "started"
        print("Signed in after restart and started the restore to a separate directory")
    browser.close()
