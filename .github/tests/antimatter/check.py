"""Exercise the browser and the client API through Umbrel's TLS endpoint."""
import os
import secrets
import sys
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright, expect

origin, phase, state_dir = sys.argv[1:]
state = Path(state_dir)
http = requests.Session()
http.trust_env = False
http.verify = os.environ["NODE_EXTRA_CA_CERTS"]
initial = sys.stdin.read()
install = phase == "install"
password_file = state / "new-password"
password = initial if install else password_file.read_text()
message = "Orion prints are ready for pickup"
attachment = b"Gallery hours: 10 to 6"


def api(path, data=None, token=None, method=None, **extra):
    headers = {"Authorization": "Bearer " + token} if token else {}
    http.cookies.clear()
    response = http.request(method or ("POST" if data else "GET"), origin + "/api/v4/" + path,
                            headers=headers, json=data, timeout=30, **extra)
    response.raise_for_status()
    return response


def signin(username, secret):
    response = api("users/login", {"login_id": username, "password": secret})
    return response.json(), response.headers["Token"]


config = api("config/client?format=old").json()
assert config["NoAccounts"] == config["EnableOpenServer"] == "false"
assert config["SiteURL"] == origin and config["Version"] == "12.0.0"
owner, token = signin("owner", password)
assert "system_admin" in owner["roles"].split()
http.cookies.clear()
member = {"username": "river", "email": "river@example.org", "password": secrets.token_hex(18)}
if install:
    assert http.post(origin + "/api/v4/users", json=member, timeout=20).status_code == 403
    team = api("teams", {"name": "orion", "display_name": "Orion Studio", "type": "I"}, token).json()
    tid = team["id"]
    guest = api("users?iid=" + team["invite_id"], member).json()
    assert "system_admin" not in guest["roles"]
    _, guest_token = signin(member["username"], member["password"])
    channel = api(f"teams/{tid}/channels/name/town-square", token=guest_token).json()
    cid = channel["id"]
    uploaded = api("files", token=guest_token, method="POST",
                   files={"files": ("hours.txt", attachment, "text/plain"), "channel_id": (None, cid)})
    file_id = uploaded.json()["file_infos"][0]["id"]
    root = api("posts", {"channel_id": cid, "message": message, "file_ids": [file_id]}, guest_token).json()
    api("posts", {"channel_id": cid, "message": "I will bring the frames.", "root_id": root["id"]}, token)
    (state / "ids").write_text(" ".join([tid, cid, file_id, root["id"]]))
else:
    tid, cid, file_id, _ = (state / "ids").read_text().split()

post_id = (state / "ids").read_text().split()[-1]
assert api(f"files/{file_id}", token=token).content == attachment
thread = api(f"posts/{post_id}/thread", token=token).json()["posts"]
assert thread[post_id]["message"] == message and len(thread) == 2
assert post_id in api(f"teams/{tid}/posts/search", {"terms": "prints", "is_or_search": False}, token).json()["posts"]

http.cookies.clear()
calls = http.get(origin + "/plugins/com.mattermost.calls/config",
                 headers={"Authorization": "Bearer " + token}, timeout=15)
calls.raise_for_status()
rtc = calls.json()
assert rtc["UDPServerPort"] == rtc["TCPServerPort"] == 18446 and rtc["ICEHostOverride"]
print("Server, database, file store, API and Calls ports verified", flush=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(locale="en-US", reduced_motion="reduce")
    page.set_default_timeout(45000)
    page.goto(origin + "/login")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("#input_loginId").fill("owner")
    field = page.locator('input[type="password"]')
    field.fill(password)
    field.press("Enter")
    expect(page.get_by_text(message, exact=True).first).to_be_visible(timeout=45000)
    if install:
        live = "The frames have arrived."
        for _ in range(10):
            if page.evaluate("""() => performance.getEntriesByType('resource').some(e =>
                   e.name.includes('/channels/') && e.name.includes('/posts'))"""):
                break
            page.wait_for_timeout(500)
        api("posts", {"channel_id": cid, "message": live}, guest_token)
        expect(page.get_by_text(live, exact=True).first).to_be_visible(timeout=20000)
    browser.close()

if install:
    updated = secrets.token_hex(24)
    api(f"users/{owner['id']}/password", {"current_password": initial, "new_password": updated}, token, "PUT")
    password_file.write_text(updated)
print("Antimatter account, invitation, attachments, thread, search and Calls settings verified on", phase)
