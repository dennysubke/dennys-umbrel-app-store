"""Run in the disposable umbrelOS test host with a loopback model provider."""
import os
from pathlib import Path
import secrets
import sys
import time

from playwright.sync_api import expect, sync_playwright

domain, phase, fixture = sys.argv[1:]
owner, master = sys.stdin.read().splitlines()
base = "https://" + domain
origin = base + ":18901"
keyfile = Path(fixture) / "client-key"
model = "openai/gpt-4.1-mini"
assert os.getenv("GITHUB_ACTIONS") == "true" and domain.endswith(".local")
assert owner and master and owner != master
expect.set_options(timeout=30000)


def verify(client, admin, page):
    for path in ["/", "/admin/dashboard", "/admin/auth-keys", "/admin/provider-credentials",
                 "/admin/usage/summary", "/p/openai/v1/models", "/mcp"]:
        resp = client.get(path, max_redirects=0)
        assert resp.status == 302 and "/app-auth" in resp.headers["location"], (path, resp.status)
    for path in ["/v1/models", "/v1/models/gpt-4.1", "/v1beta/models"]:
        assert client.get(path, max_redirects=0).status == 401, path
    for path in ["/v1/chat/completions", "/v1/responses", "/v1/responses/compact",
                 "/v1/embeddings", "/v1/messages", "/v1/messages/count_tokens",
                 "/v1beta/models/gemini-2.5-flash:generateContent", "/v1beta/decisions"]:
        assert client.post(path, data={}, max_redirects=0).status == 401, path
    print("Management routes gated by Umbrel. Anonymous model calls rejected.")
    assert admin.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert admin.get("/admin/provider-credentials").status == 401
    page.goto("/admin/dashboard")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("#authDialogApiKey").fill(master)
    page.locator("#authDialogApiKey").press("Enter")
    expect(page.locator("#authDialogApiKey")).to_be_hidden()
    expect(page.get_by_text("Usage Overview", exact=True)).to_be_visible()
    headers = {"Authorization": "Bearer " + master, "Origin": origin}
    if phase == "install":
        credential = secrets.token_urlsafe(27)
        result = admin.put("/admin/provider-credentials", headers=headers, data={
            "name": "openai", "type": "openai", "api_keys": [credential],
            "models": ["gpt-4.1-mini", "gpt-4.1"], "base_url": "http://127.0.0.1:18345/v1",
        })
        assert result.ok, result.status
        assert credential not in admin.get("/admin/provider-credentials", headers=headers).text()
        for _ in range(30):
            if model in [m["id"] for m in admin.get("/v1/models", headers=headers).json()["data"]]:
                break
            time.sleep(1)
        result = admin.post("/admin/auth-keys", headers=headers, data={
            "name": "Field notes", "user_path": "/studio/research",
            "allowed_models": [model], "api_access": ["openai"],
        })
        assert result.status == 201, result.status
        keyfile.write_text(result.json()["value"])
    client_key = {"Authorization": "Bearer " + keyfile.read_text()}
    assert admin.get("/admin/auth-keys", headers=client_key).status == 403
    assert client.get("/admin/dashboard", headers=client_key, max_redirects=0).status == 302
    for _ in range(30):
        result = client.get("/v1/models", headers=client_key, max_redirects=0)
        assert result.ok, result.status
        if [m["id"] for m in result.json()["data"]] == [model]:
            break
        time.sleep(1)
    else:
        raise AssertionError("Unexpected models visible to restricted key")
    data = {"messages": [{"role": "user", "content": "Where does the team meet?"}], "stream": False}
    for selected in ("openai/gpt-4.1", model):
        resp = client.post("/v1/chat/completions", headers=client_key, max_redirects=0,
                           data=dict(data, model=selected))
        if selected != model:
            assert resp.status in (400, 403, 404), resp.status
        else:
            assert resp.ok, resp.status
            assert resp.json()["choices"][0]["message"]["content"] == "North Pier"
    for _ in range(30):
        usage = admin.get("/admin/usage/summary", headers=headers).json()
        if usage["total_tokens"] >= (54 if phase == "install" else 108):
            break
        time.sleep(1)
    else:
        raise AssertionError("Missing usage history")
    page.goto("/admin/dashboard/users")
    expect(page.get_by_text("research", exact=False).first).to_be_visible()
    print(phase, "Dashboard login, restricted key, provider, chat response and usage verified")


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin + "/") else r.abort())
    client = pw.request.new_context(base_url=origin)
    verify(client, context.request, context.new_page())
    client.dispose()
    browser.close()
