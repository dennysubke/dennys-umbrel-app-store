"""Use the disposable Umbrel's trusted HTTPS endpoint and synthetic credentials."""
import json
import os
from pathlib import Path
import secrets
import sys
import time

from playwright.sync_api import sync_playwright


origin = f"https://{sys.argv[1]}:18090"
first = sys.argv[2] == "install"
fixture = Path(os.environ["RUNNER_TEMP"]) / "beszel"
initial = sys.stdin.read().strip()
identity = "admin@umbrel.local"
if first:
    (fixture / "changed").write_text(secrets.token_urlsafe(24))
changed = (fixture / "changed").read_text()
password = initial if first else changed

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    page = browser.new_page(base_url=origin)
    page.set_default_timeout(20000)
    anon = pw.request.new_context(base_url=origin)
    assert anon.get("/api/health").ok
    assert anon.get("/api/beszel/first-run").json()["firstRun"] is False
    assert anon.get("/api/beszel/info").status in (401, 403)
    assert anon.post("/api/beszel/create-user", data={}).status >= 400

    def authenticate(collection, secret):
        response = anon.post(f"/api/collections/{collection}/auth-with-password",
                             data={"identity": identity, "password": secret})
        assert response.ok, (collection, response.status)
        return response.json()

    auth = authenticate("users", password)
    client = pw.request.new_context(base_url=origin, extra_http_headers={"Authorization": auth["token"]})

    def records(collection):
        response = client.get(f"/api/collections/{collection}/records")
        assert response.ok, (collection, response.status)
        return response.json()["items"]

    info = client.get("/api/beszel/info").json()
    assert info["v"] == "0.21.2" and info["key"].startswith("ssh-ed25519 ")
    for attempt in range(60):
        systems = records("systems")
        if len(systems) == 1 and systems[0]["status"] == "up" and records("container_stats"):
            break
        time.sleep(2)
    else:
        raise RuntimeError("Missing live host or container measurements")

    system, = systems
    assert system["host"] == "/beszel_socket/beszel.sock" and system["info"]["v"] == info["v"]
    assert system["info"]["mp"] > 0
    assert any("denny-beszel_hub_1" in c["name"] for c in records("containers"))
    assert len(records("fingerprints")) == 1
    assert records("system_stats")
    assert client.get("/api/beszel/containers/logs").status >= 400

    page.goto("/")
    page.locator("#email").fill(identity)
    page.locator("#pass").fill(password)
    page.locator("#pass").press("Enter")
    label = "Umbrel" if first else "Umbrel Home"
    page.get_by_text(label, exact=True).first.wait_for()
    page.get_by_text(label, exact=True).first.click()
    page.wait_for_url("**/system/**")
    page.get_by_text("CPU Usage", exact=True).first.wait_for()

    state = fixture / "initial.json"
    if first:
        state.write_text(json.dumps([system["id"], info["key"], records("system_stats")[0]["id"]]))
        assert client.patch("/api/collections/systems/records/" + system["id"], data={"name": "Umbrel Home"}).ok
        admin = authenticate("_superusers", initial)
        response = anon.patch("/api/collections/users/records/" + auth["record"]["id"],
                              headers={"Authorization": admin["token"]},
                              data={"password": changed, "passwordConfirm": changed})
        assert response.ok, response.status
    else:
        sid, key, sample = json.loads(state.read_text())
        assert (system["id"], info["key"], system["name"]) == (sid, key, "Umbrel Home")
        # Beszel grants system members list access to statistics. The single-record
        # view is reserved for superusers. Check the original ID in the chart data.
        assert any(row["id"] == sample and row["system"] == sid for row in records("system_stats"))
        assert not anon.post("/api/collections/users/auth-with-password",
                             data={"identity": identity, "password": initial}).ok
    browser.close()
