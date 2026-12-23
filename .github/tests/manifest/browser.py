"""Test the dashboard and a separate, cookie-free client on Umbrel's LAN address."""
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

domain, = sys.argv[1:]
base = "https://" + domain
origin = base + ":2099"
owner, password = [sys.stdin.readline().strip() for _ in range(2)]
user = "alex@example.test"
paths = ["/v1/models", "/v1/chat/completions", "/v1/responses", "/v1/messages"]


def check_gateway(client):
    for path in ("/", "/setup", "/api/v1/setup/status", "/api/v1/agents", "/api/auth/get-session", "/api/v1/health"):
        response = client.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    for path in paths:
        method = "GET" if path == "/v1/models" else "POST"
        response = client.fetch(path, method=method, max_redirects=0)
        assert response.status == 401 and response.json()["error"]["code"] == "manifest_auth", path


def verify(page, client, phase, key):
    api = page.context.request
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    status = api.get("/api/v1/setup/status").json()
    assert status["isSelfHosted"] and status["ollamaAvailable"] and not status["signupsEnabled"]
    assert status["needsSetup"] == (phase == "install")
    if phase == "install":
        page.get_by_placeholder("Your name").fill("Alex Taylor")
        page.get_by_placeholder("Re-enter password").fill(password)
    page.locator('input[type="email"]').fill(user)
    page.locator('input[type="password"]').first.fill(password)
    with page.expect_response("**/api/auth/sign-in/email") as login:
        page.locator('form button[type="submit"]').click()
    assert login.value.ok, login.value.status
    assert api.get("/api/auth/get-session").json()["user"]["email"] == user
    assert not api.get("/api/v1/setup/status").json()["needsSetup"]
    headers = {"Origin": origin}
    if phase == "install":
        created = api.post("/api/v1/agents", headers=headers, data={
            "name": "umbrel", "record_messages": True, "autofix_enabled": False,
        })
        assert created.ok, created.status
        key = created.json()["apiKey"]
        connected = api.post("/api/v1/routing/umbrel/providers", headers=headers, data={
            "provider": "ollama", "authType": "local",
        })
        assert connected.ok, connected.status
    assert key
    bearer = {"Authorization": "Bearer " + key}
    for _ in range(30):
        response = client.get("/v1/models", headers=bearer, max_redirects=0)
        assert response.status == 200, response.status
        ids = [row["id"] for row in response.json()["data"]]
        model = next((name for name in ids if name.endswith("llama3.2:3b")), None)
        if model:
            break
        time.sleep(1)
    assert model, "Ollama model not discovered"
    answer = client.post("/v1/chat/completions", headers=bearer, data={
        "model": model, "messages": [{"role": "user", "content": "Umbrel test message"}], "stream": False,
    }, max_redirects=0)
    assert answer.ok, answer.status
    assert answer.json()["choices"][0]["message"]["content"] == "Local test answer"
    print(phase, "Verified HTTPS, sign-in, model discovery and a local chat completion with a separate client")
    return key


# Keep the gateway key in memory while restarting Umbrel's app containers.
key = None
with sync_playwright() as pw:
    for phase in ("install", "restart"):
        subprocess.run(["bash", Path(__file__).with_name("services.sh"), phase], check=True)
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
        context.route("**/*", lambda r: r.continue_() if urlparse(r.request.url).hostname == domain else r.abort())
        client = pw.request.new_context(base_url=origin)
        check_gateway(client)
        assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                    headers={"Origin": base}).ok
        page = context.new_page()
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name="Open Manifest LLM Gateway").click()
            page.wait_for_url(origin + "/**")
        key = verify(page, client, phase, key)
        client.dispose()
        browser.close()
