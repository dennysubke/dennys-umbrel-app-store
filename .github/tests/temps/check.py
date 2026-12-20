"""Install a real project on an ephemeral Umbrel and check it across a stop/start."""
import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

domain, stage, lan = sys.argv[1:]
dashboard = "https://" + domain
origin = dashboard + ":18948"
root = Path(os.environ["RUNNER_TEMP"]) / "temps"
creds = json.loads((root / "credentials.json").read_text())
fixture = root / "project.json"

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context()
    api = context.request
    anonymous = api.get(origin + "/", max_redirects=0)
    assert anonymous.status == 302 and "/app-auth" in anonymous.headers["location"]
    assert api.post(dashboard + "/trpc/user.login", data={"password": os.environ["TEMPS_OWNER"]},
                    headers={"Origin": dashboard}).ok
    page = context.new_page()
    assert page.goto(origin + "/", wait_until="domcontentloaded").ok
    page.locator('input[type="password"]').first.wait_for()
    print("Umbrel login and Temps sign-in page verified")

    def request(path, data=None):
        response = api.fetch(origin + "/api" + path, method="POST" if data is not None else "GET",
                             headers={"Origin": origin}, data=data, timeout=90000, max_redirects=0)
        if not response.ok:
            print("Request failed", path, response.status)
            if path != "/auth/login":
                print(response.text()[:400])
            raise AssertionError(path)
        return response.json()

    request("/auth/login", {"email": creds["defaultUsername"], "password": creds["defaultPassword"]})
    print("Signed in with the password displayed by Umbrel")
    if stage == "install":
        project = request("/projects", {
            "name": "umbrel-demo", "directory": ".", "main_branch": "main",
            "preset": "dockerfile", "storage_service_ids": [], "source_type": "docker_image",
            "exposed_port": 8080, "is_web_app": True,
        })
        prefix = f"/projects/{project['id']}"
        env = next(e for e in request(prefix + "/environments") if e["name"] == "production")
        deployment = request(prefix + f"/environments/{env['id']}/deploy/image", {
            "image_ref": "nginx/nginx-unprivileged:1.30.9-alpine@sha256:4d4a6da0f8f556d28219a23cf9560936a6c340575989adb5446e56847bf74829"
        })
        fixture.write_text(json.dumps([prefix, deployment["id"], env["main_url"]]))
    prefix, deployment_id, url = json.loads(fixture.read_text())
    for attempt in range(90):
        result = request(f"{prefix}/deployments/{deployment_id}")
        state = (result.get("state") or result.get("status", "unknown")).lower()
        if state in ("completed", "deployed", "active", "succeeded"):
            break
        if state in ("failed", "error", "cancelled", "errored"):
            jobs = request(f"{prefix}/deployments/{deployment_id}/jobs")
            if isinstance(jobs, list):
                print([(job.get("name"), job.get("status")) for job in jobs])
            raise AssertionError("Deployment " + state)
        time.sleep(3)
    else:
        raise AssertionError("Timed out in " + state)
    print("Verified project state", state)
    hostname = urlsplit(url if "://" in url else "//" + url).hostname
    assert hostname
    # Keep console cookies off the project origin. Exercise the same Host
    # routing as a browser with a LAN DNS record for this environment.
    visitor = pw.request.new_context()
    for attempt in range(40):
        result = visitor.get(f"http://{lan}:18949/", headers={"Host": hostname}, max_redirects=0)
        if result.ok and "Welcome to nginx!" in result.text():
            break
        time.sleep(2)
    else:
        raise AssertionError(("Project route unavailable", result.status))
    print("Deployment served on the project port after", stage)
    visitor.dispose()
    browser.close()
