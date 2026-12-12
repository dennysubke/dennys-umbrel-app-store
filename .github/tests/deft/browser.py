"""Exercise a clean Deft installation and an independent login after a restart."""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

origin = os.environ["DEFT_ORIGIN"]
dashboard = os.environ["DEFT_DASHBOARD"]
state = Path(os.environ["RUNNER_TEMP"]) / "deft-ids.json"
install = sys.argv[1] == "install"
email = "alex@example.com"
password = "Disposable-Deft-Only-8960!"
attachment = b"Team review on Thursday.\n"

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    client = context.request
    for path in ("/", "/signup", "/api/auth/signup"):
        response = client.fetch(path, method="POST" if path.startswith("/api") else "GET",
                                max_redirects=0)
        assert response.status in (302, 303, 307, 308, 401, 403), (path, response.status)
    assert client.get("/api/auth/has-workspace").json() == {"hasWorkspace": not install}
    assert client.get("/api/auth/me").status == 401
    metadata = client.get("/.well-known/oauth-authorization-server").json()
    assert metadata["token_endpoint"] == origin + "/oauth/token"
    assert client.get("/oauth/authorize").ok
    page = context.new_page()
    page.set_default_timeout(45000)
    if install:
        assert client.post(dashboard + "/trpc/user.login",
                           data={"password": "disposable-deft-host"},
                           headers={"Origin": dashboard}).ok
        page.goto("/signup")
        page.get_by_placeholder("Full name").fill("Alex Example")
        page.get_by_placeholder("Your team or company").fill("Umbrel Studio")
    else:
        page.goto("/login")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator('input[type=email]').fill(email)
    page.locator('input[type=password]').fill(password)
    endpoint = "/api/auth/signup" if install else "/api/auth/login"
    with page.expect_response(lambda r: r.url == origin + endpoint and r.request.method == "POST") as login:
        page.locator('form button[type=submit]').click()
    assert login.value.ok, login.value.status
    token = login.value.json()["accessToken"]
    headers = {"Authorization": f"Bearer {token}", "Origin": origin}
    if install:
        page.get_by_text("Skip for now", exact=True).click()
        assert client.post("/api/auth/signup", headers={"Origin": origin}, data={
            "email": "second@example.com", "name": "Second", "org_name": "Other", "password": password
        }).status == 403
    page.wait_for_url("**/dashboard")

    def call(method, route, **kwargs):
        response = client.fetch(route, method=method, headers=headers, **kwargs)
        assert response.ok, (method, route, response.status)
        return response

    me = call("GET", "/api/auth/me").json()
    assert me["user"]["role"] == "owner" and me["org"]["name"] == "Umbrel Studio"
    # Authenticate a real Socket.IO connection over the browser's trusted origin.
    assert page.evaluate("""token => new Promise((resolve, reject) => {
        const ws = new WebSocket('wss://' + location.host + '/socket.io/?EIO=4&transport=websocket')
        const timer = setTimeout(() => { ws.close(); reject(Error('socket timeout')) }, 15000)
        ws.onmessage = ({data}) => {
            if (data.startsWith('0{')) ws.send('40' + JSON.stringify({token}))
            if (data.startsWith('40{')) { clearTimeout(timer); ws.close(); resolve(true) }
        }
        ws.onerror = () => reject(Error('socket error'))
    })""", token)
    if install:
        project = call("POST", "/api/projects", data={"name": "Launch", "prefix": "LAU"}).json()
        task = call("POST", "/api/tasks", data={
            "title": "Review launch notes", "project_id": project["id"]
        }).json()
        file = call("POST", "/api/upload?task_id=" + task["id"], multipart={
            "file": {"name": "notes.txt", "mimeType": "text/plain", "buffer": attachment}
        }).json()
        state.write_text(json.dumps([task["id"], file["url"]]))
    task_id, url = json.loads(state.read_text())
    assert call("GET", "/api/tasks/" + task_id).json()["title"] == "Review launch notes"
    assert call("GET", url).body() == attachment
    print("Verified HTTPS, owner login, Socket.IO, project task and file on", sys.argv[1])
    if install:
        # A teammate has no Umbrel cookie and joins with a private invite link.
        invite = call("POST", "/api/members/invite", data={"email": "sam@example.com"}).json()
        assert invite["invite_url"].startswith(origin + "/invite#token=")
        member = browser.new_context(locale="en-US", base_url=origin)
        guest_page = member.new_page()
        guest_page.goto(invite["invite_url"])
        guest_page.get_by_placeholder("Full name").fill("Sam Example")
        guest_page.locator('input[type=password]').fill("Disposable-Teammate-Only-8960!")
        with guest_page.expect_response(lambda r: r.url == origin + "/api/invites/accept"
                                        and r.request.method == "POST") as accepted:
            guest_page.locator('form button[type=submit]').click()
        assert accepted.value.ok, accepted.value.status
        joined = accepted.value.json()
        assert joined["user"]["id"] == invite["user_id"] and joined["org_id"] == me["org"]["id"]
        member.close()
        print("Verified private invitation in a second browser context without an Umbrel session")
    browser.close()
