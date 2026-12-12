"""Use the Umbrel login and Securo's real UI on a disposable HTTPS installation."""
import io
import json
import os
import sys
import zipfile
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

origin = os.environ["SECURO_ORIGIN"]
dashboard = os.environ["SECURO_DASHBOARD"]
state = Path(os.environ["RUNNER_TEMP"]) / "securo-ids.json"
install = sys.argv[1] == "install"
email = "alex@example.com"
password = "Disposable-Securo-Only-8948!"
receipt = b"<receipt><total>16.45</total></receipt>"

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    client = context.request
    for route in ("/", "/setup", "/api/health", "/api/setup/status"):
        assert client.get(origin + route, max_redirects=0).status == 302
    assert client.post(dashboard + "/trpc/user.login",
                       data={"password": "disposable-securo-host"},
                       headers={"Origin": dashboard}).ok
    assert client.get("/api/setup/status").json()["has_users"] is not install
    assert client.get("/api/admin/registration-status").json()["enabled"] is False
    page = context.new_page()
    page.set_default_timeout(30000)
    page.goto(origin + "/")
    page.wait_for_url(origin + ("/setup" if install else "/login"))
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if install:
        page.locator("#name").fill("Alex")
        page.locator("#confirmPassword").fill(password)
    page.locator("#email").fill(email)
    page.locator("#password").fill(password)
    page.locator('form button[type="submit"]').click()
    page.wait_for_function("() => !!localStorage.getItem('token')")
    token = page.evaluate("localStorage.getItem('token')")
    headers = {"Authorization": f"Bearer {token}", "Origin": origin}

    def call(method, route, **kwargs):
        response = client.fetch(origin + "/api" + route, method=method, headers=headers, **kwargs)
        assert response.ok, (method, route, response.status)
        return response

    assert call("GET", "/users/me").json()["is_superuser"]
    options = call("POST", "/auth/passkeys/register/options", data={"name": "Demo"}).json()
    assert options["options"]["rp"]["id"] == urlparse(origin).hostname
    if install:
        assert client.post("/api/auth/register", data={
            "email": "second@example.com", "password": password
        }).status == 403
        wallet = call("GET", "/accounts").json()[0]
        tx = call("POST", "/transactions", data={
            "account_id": wallet["id"], "date": date.today().isoformat(),
            "type": "debit", "amount": "16.45", "description": "Groceries"
        }).json()
        path = f"/transactions/{tx['id']}"
        attachment = call("POST", path + "/attachments", multipart={
            "file": {"name": "receipt.xml", "mimeType": "application/xml", "buffer": receipt}
        }).json()
        backup = call("POST", "/backups/run").json()
        state.write_text(json.dumps([path, attachment["id"], backup["id"]]))

    path, attachment_id, backup_id = json.loads(state.read_text())
    assert call("GET", path).json()["description"] == "Groceries"
    assert call("GET", f"{path}/attachments/{attachment_id}").body() == receipt
    archive = call("GET", f"/backups/{backup_id}/download").body()
    with zipfile.ZipFile(io.BytesIO(archive)) as backup:
        assert backup.namelist() and backup.testzip() is None
    print("Verified HTTPS login, passkey origin, transaction, receipt and backup on", sys.argv[1])
    browser.close()
