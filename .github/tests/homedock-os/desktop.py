"""Exercise the upstream setup and login protocol on a disposable Umbrel."""
import base64
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

dashboard = "https://" + sys.argv[1]
origin = dashboard + ":8987"
first_run = sys.argv[2] == "install"
username = "testowner"
password = os.environ["HD_ACCOUNT"]

# Use a small, pinned two-architecture fixture in the catalog's advanced editor.
# The resulting Compose file must be processed, deployed and linked by HomeDock.
fixture = """
services:
  it-tools:
    image: busybox:1.37.0@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec
    container_name: it-tools
    ports: ["18970:8000"]
    volumes: ["[[INSTALL_PATH]]/it-tools:/www"]
    command: ["sh", "-ec", "test -s /www/index.html || echo home-dock-test >/www/index.html; exec httpd -f -p 8000 -h /www"]
    restart: unless-stopped
"""


def encrypt(public_key, message):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "key.pem"
        path.write_text(public_key)
        raw = subprocess.check_output([
            "openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", str(path),
            "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256",
            "-pkeyopt", "rsa_mgf1_md:sha256",
        ], input=message.encode())
        return base64.b64encode(raw).decode()


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context()
    api = context.request
    anonymous = api.get(origin + "/", max_redirects=0)
    assert anonymous.status == 302 and "/app-auth" in anonymous.headers["location"]
    assert api.post(dashboard + "/trpc/user.login", data={"password": os.environ["HD_OWNER"]},
                    headers={"Origin": dashboard}).ok
    page = context.new_page()

    def load(path, expected):
        assert page.goto(origin + path, wait_until="domcontentloaded").ok
        assert page.url == origin + expected, page.url
        return page.locator('meta[name="homedock_csrf_token"]').get_attribute("content")

    def call(path, data=None):
        headers = {"X-HomeDock-CSRF-Token": csrf, "Origin": origin}
        if data is None:
            response = api.get(origin + path, headers=headers)
        else:
            response = api.post(origin + path, headers=headers, data=data, timeout=120000)
        assert response.ok, (path, response.status)
        return response.json()

    if first_run:
        print("Creating an account in the initial setup window", flush=True)
        csrf = load("/", "/onboarding")
        page.locator("body input, body button").first.wait_for(state="attached")
        key = call("/api/pksend")
        setup = json.dumps({"user_name": username, "user_password": password})
        assert call("/api/onboarding", {"encrypted_data": encrypt(key["public_key"], setup)})["status"] == "success"

    print("Signing in and rendering the desktop", flush=True)
    csrf = load("/", "/")
    key = call("/api/pksend")
    assert call("/api/pcrypt", {"token": key["token"], "password": encrypt(key["public_key"], password)})["status"] == "success"
    result = call("/login", {"username": username, "token": key["token"], "homedock_csrf_token": csrf})
    assert result["status"] == "success"
    csrf = load("/dashboard", "/dashboard")
    page.wait_for_function("document.querySelector('#app-desktop-root').querySelectorAll('*').length > 40")
    assert any(c["name"] == "homedock_session" and c["secure"] and c["httpOnly"] for c in context.cookies())
    print("Checking File Explorer storage over HTTPS", flush=True)
    headers = {"X-HomeDock-CSRF-Token": csrf, "Origin": origin}
    document = b"HomeDock restart check"
    if first_run:
        saved = api.post(origin + "/api/storage/edit", headers=headers, multipart={
            "path": "Documents",
            "file": {"name": "restart.txt", "mimeType": "text/plain", "buffer": document},
        })
        assert saved.ok and saved.json()["path"] == "Documents/restart.txt"
    listing = call("/api/storage/files?path=Documents")["files"]
    assert any(item["name"] == "Documents/restart.txt" for item in listing)
    download = api.get(origin + "/api/storage/download?file=Documents/restart.txt", headers=headers)
    assert download.ok and download.body() == document

    assert call("/api/get-appstore-info?containerName=it-tools")["success"]
    if first_run:
        print("Deploying the test web app through HomeDock", flush=True)
        assert call("/api/process-config", {"containerName": "it-tools", "configType": "advanced", "ymlContent": fixture})["success"]
        assert call("/api/app-store-install-container", {"containerName": "it-tools"})["success"]
        assert not call("/api/get-installation-status")["errors"]
    response = call("/api/check-port", {"port": 18970})
    assert response["available"] and response["url"] == "http://" + sys.argv[1] + ":18970", response
    browser.close()
