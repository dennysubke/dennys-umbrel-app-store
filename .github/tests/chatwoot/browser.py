"""Use the Umbrel HTTPS gateway, the Chatwoot forms and the authenticated API."""
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


domain, phase, folder = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18520"
owner, admin = sys.stdin.read().splitlines()
email = "owner@example.org"
record = Path(folder) / "record.json"
blocked = (302, 303, 307, 308, 401, 403)


def checked(response):
    assert response.ok, (urlsplit(response.url).path, response.status)
    return response.json()


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    anonymous = pw.request.new_context(base_url=origin)
    for route in ["/", "/installation/onboarding", "/api", "/app/login", "/widget", "/cable"]:
        assert anonymous.get(route, max_redirects=0).status in blocked, route
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    status = checked(api.get("/api"))
    assert status["data_services"] == status["queue_services"] == "ok"
    print("Verified HTTPS, Umbrel login, PostgreSQL and Redis after", phase)
    page = context.new_page()
    page.set_default_timeout(60000)
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext")
    if phase == "install":
        page.locator("#user_name").fill("Morgan River")
        page.locator("#user_company").fill("River Works")
        page.locator("#user_email").fill(email)
        page.locator("#user_password").fill(admin)
        page.locator("#subscribe_to_updates").uncheck()
        with page.expect_navigation(wait_until="domcontentloaded"):
            page.locator('form[action="/installation/onboarding"] [type="submit"]').click()
        print("Completed the initial administrator form")
    assert api.get("/installation/onboarding", max_redirects=0).status in (302, 303)
    page.goto("/app/login", wait_until="domcontentloaded")
    page.locator('form input[type="text"]').first.fill(email)
    page.locator('form input[type="password"]').fill(admin)
    with page.expect_response(lambda r: r.url.endswith("/auth/sign_in") and r.request.method == "POST") as login:
        page.locator('form button[type="submit"]').click()
    assert login.value.ok, login.value.status
    headers = {k: login.value.headers[k] for k in ("access-token", "client", "uid")}
    headers["Origin"] = origin
    # Chatwoot replaces the login document immediately. Read the profile
    # from the signed-in session after navigation, while the dashboard is open.
    page.wait_for_url("**/app/accounts/**", wait_until="domcontentloaded")
    user = checked(api.get("/api/v1/profile", headers=headers))
    assert user["confirmed"] and user["type"] == "SuperAdmin"
    account = user["accounts"][0]["id"]
    root = f"/api/v1/accounts/{account}"
    print("Signed in through the Chatwoot UI")
    subscribed = page.evaluate("""params => new Promise(resolve => {
        const ws = new WebSocket('wss://' + location.host + '/cable', ['actioncable-v1-json']);
        const timer = setTimeout(() => { ws.close(); resolve(false) }, 20000);
        ws.onmessage = event => {
            const frame = JSON.parse(event.data);
            if (frame.type === 'welcome')
                ws.send(JSON.stringify({command: 'subscribe', identifier: JSON.stringify(params)}));
            if (frame.type === 'confirm_subscription') {
                clearTimeout(timer);
                ws.close();
                resolve(true);
            }
        };
    })""", {"channel": "RoomChannel", "pubsub_token": user["pubsub_token"],
             "account_id": account, "user_id": user["id"]})
    assert subscribed
    print("Confirmed an authenticated Action Cable subscription")
    if phase == "install":
        inbox = checked(api.post(root + "/inboxes", headers=headers, data={
            "name": "Product support", "channel": {"type": "api"}}))["id"]
        contact = checked(api.post(root + "/contacts", headers=headers, data={
            "name": "Robin North", "email": "robin@example.org"}))["payload"]["contact"]["id"]
        thread = checked(api.post(root + "/conversations", headers=headers, data={
            "inbox_id": inbox, "source_id": "test-inquiry", "contact_id": contact,
            "message": {"content": "Can I change my order?", "message_type": "incoming"}}))["id"]
        # Exercise the browser's real multipart encoding, as the dashboard does.
        note = page.evaluate("""async ({url, headers}) => {
            const form = new FormData();
            form.append("content", "Check the packing list");
            form.append("attachments[]", new File(["Two lamps"], "list.txt", {type: "text/plain"}));
            form.append("private", "true");
            form.append("echo_id", "private-note");
            const response = await fetch(url, {method: "POST", headers, body: form});
            const data = await response.json();
            if (!response.ok) {
                const reason = String(data.error || data.message || "request failed")
                    .replace(/[A-Za-z0-9_-]{20,}/g, "[redacted]").slice(0, 180);
                throw new Error("Chatwoot file upload " + response.status + " " + reason);
            }
            return data;
        }""", {"url": f"{root}/conversations/{thread}/messages", "headers": headers})
        assert note["private"]
        record.write_text(json.dumps([contact, thread, note["id"]]))
    contact, thread, note_id = json.loads(record.read_text())
    assert checked(api.get(f"{root}/contacts/{contact}", headers=headers))["payload"]["name"] == "Robin North"
    messages = checked(api.get(f"{root}/conversations/{thread}/messages", headers=headers))["payload"]
    assert any(msg["content"] == "Can I change my order?" for msg in messages)
    note = next(msg for msg in messages if msg["id"] == note_id and msg["private"])
    assert note["content"] == "Check the packing list"
    attachment = note["attachments"][0]["data_url"]
    assert attachment.startswith(origin + "/")
    assert anonymous.get(attachment, max_redirects=0).status in blocked
    assert api.get(attachment).body() == b"Two lamps"
    print("Verified a contact, customer message, private note and attachment after", phase)
    if phase == "restart":
        assert api.post("/auth/password", data={"email": email, "redirect_url": origin + "/app/auth/password/edit"},
                        headers={"Origin": origin}).ok
        print("Requested password reset for the local test mailbox")
    browser.close()
