"""Use the shipped web UI and archive API through the Umbrel HTTPS gateway."""
import os
from pathlib import Path
import secrets
import sys
import time
from playwright.sync_api import sync_playwright

origin = f"https://{sys.argv[1]}:2350"
stage = sys.argv[2]
first = stage == "install"
initial = sys.stdin.read().strip()
fixture = Path(os.environ["RUNNER_TEMP"]) / "paperless-ai"
if first:
    (fixture / "changed").write_text("Harbour!" + secrets.token_hex(16))
changed = (fixture / "changed").read_text()
headers = {"Origin": origin, "X-Requested-With": "Paperless-AI"}
sample = b"Northport invoice 4207. Paid on 4 November. This is a local test document.\n"
provider = "http://127.0.0.1:17890"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    assert client.get("/health").ok
    state = client.get("/api/session").json()
    assert not state["needsUser"] and not state["authenticated"] and state["setupRequired"] == first
    assert client.get("/api/setup/defaults").status == 401
    assert client.get("/api/documents").status == 401
    if not first:
        assert client.post("/api/auth/login", headers=headers,
                           data={"username": "admin", "password": initial}).status == 401
    page = context.new_page()
    page.set_default_timeout(30000)
    page.goto("/", wait_until="domcontentloaded")
    page.fill("#username", "admin")
    page.fill("#password", initial if first else changed)
    with page.expect_response("**/api/auth/login") as answer:
        page.click('button[type="submit"]')
    assert answer.value.ok
    assert any(c["secure"] and c["httpOnly"] for c in context.cookies())
    me = client.get("/api/session").json()
    assert me["authenticated"] and me["user"]["role"] == "admin"
    print("Signed in through HTTPS", stage)
    if first:
        page.wait_for_url("**/setup")
        assert not client.get("/api/setup/defaults").json()["needsUser"]
        pl = client.post("/api/setup/test-paperless", headers=headers,
                         data={"url": provider, "token": "test-only"}).json()
        assert pl["ok"] and pl["details"]["apiVersion"] == 10 and not pl["details"]["missingPermissions"], pl
        ai = {"provider": "ollama", "ollama": {"url": provider, "model": "demo:latest"}}
        assert client.post("/api/setup/test-ai", headers=headers, data={"ai": ai}).json()["ok"]
        config = {
            "archive": {"mode": "builtin", "builtin": {
                "consumeDir": "/scans", "consumeAfter": "move", "consumePollSeconds": 2}},
            "libraryName": "Test library", "ai": ai,
            "processing": {"automatic": False}, "rag": {"enabled": False},
        }
        assert client.post("/api/setup", headers=headers, data={"config": config}).ok
        def upload():
            return client.post("/api/documents/upload", headers=headers, multipart={
                "skipAnalysis": "true", "title": "Northport invoice",
                "file": {"name": "invoice.txt", "mimeType": "text/plain", "buffer": sample},
            }).json()["results"][0]["status"]
        assert upload() == "stored"
        assert upload() == "duplicate"
        assert client.post("/api/account/password", headers=headers,
                           data={"currentPassword": initial, "newPassword": changed}).ok
        print("Verified provider checks, built-in setup, upload, duplicate detection and password change")
    expected = 2 if stage == "remount" else 1
    for _ in range(45):
        docs = client.get("/api/documents").json()
        if docs["count"] == expected and (stage != "remount" or
                any(d["title"] == "Scanner delivery receipt" for d in docs["results"])):
            break
        time.sleep(1)
    assert docs["count"] == expected, docs["count"]
    if stage == "remount":
        assert any(d["title"] == "Scanner delivery receipt" for d in docs["results"])
        print("Verified watched file and applied title from the local Ollama fixture")
    doc = next(d for d in docs["results"] if d["title"] == "Northport invoice")
    assert client.get(f"/api/documents/{doc['id']}/file?original=true").body() == sample
    page.goto("/documents", wait_until="domcontentloaded")
    page.get_by_text("Northport invoice", exact=True).first.wait_for()
    print("Verified archive and original file", stage)
    browser.close()
