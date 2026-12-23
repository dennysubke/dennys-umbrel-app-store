"""Exercise the actual Umbrel HTTPS origin with a separate API client."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

domain, phase, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28422"
owner, password = [sys.stdin.readline().strip() for _ in range(2)]
state = Path(fixture) / "maxun.json"
email = "robot@example.test"
title = "Store metadata snapshot"
# Use an immutable document owned by this store. The scraper returns the
# rendered body, which does not include a page's HTML title.
source = ("https://raw.githubusercontent.com/dennysubke/dennys-umbrel-app-store/"
          "b0379bf4b35d1dbde6edea98a7e6f621c6e04d58/umbrel-app-store.yml")
marker = "Choose the ID for your app store"
expect.set_options(timeout=45000)


def check_access(client):
    for path in ("/", "/auth/current-user", "/storage/recordings", "/api-docs/",
                 "/maxun-run-screenshots/test/test", "/socket.io/?transport=polling&EIO=4"):
        r = client.get(path, max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
    for path in ("/api/robots", "/api/sdk/status"):
        assert client.get(path, max_redirects=0).status == 401, path
        assert client.get(path, headers={"X-API-Key": "invalid"}, max_redirects=0).status == 403, path


def enter(page):
    api = page.request
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Maxun", exact=True).click()
        page.wait_for_url(origin + "/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.locator('input[name="email"]')).to_be_visible()
    if phase == "install":
        page.locator('a[href="/register"]').click()
        page.wait_for_url("**/register")
    page.locator('input[name="email"]').fill(email)
    page.locator('input[name="password"]').fill(password)
    page.locator('form button[type="submit"]').click()
    expect(page.get_by_text("My Robots", exact=True)).to_be_visible()
    assert api.get("/auth/current-user").json()["user"]["email"] == email
    assert api.get("/minio/health/ready").status == 404
    assert api.get("/maxun-documents/private").status == 404
    assert api.get("/maxun-run-screenshots/").status == 404
    page.goto("/robots/create")
    page.get_by_text("Crawl", exact=True).click()
    expect(page.get_by_placeholder("Example: YC Companies Crawler")).to_be_visible()
    page.get_by_alt_text("Maxun Logo").first.evaluate("img => img.decode()")
    print("Verified dashboard, access control, registration and robot editor", phase)


def run_robot(api, client):
    private = api.post("/storage/recordings/scrape", data={"name": "Blocked", "url": "http://127.0.0.1/"})
    assert private.status == 400
    created = api.post("/storage/recordings/scrape", data={
        "name": title, "url": source, "formats": ["text", "screenshot-visible"],
    })
    assert created.status == 201, created.status
    robot = created.json()["robot"]["recording_meta"]["id"]
    key = api.post("/auth/generate-api-key", data={}).json()["api_key"]
    headers = {"X-API-Key": key}
    assert client.get("/api/sdk/status", headers=headers).json()["email"] == email
    print("Running a scrape of the pinned store manifest in the bundled browser")
    response = client.post(f"/api/sdk/robots/{robot}/execute", headers=headers, data={}, timeout=180000)
    assert response.ok, response.status
    run = response.json()["data"]
    assert run["status"] == "success", run["status"]
    body = run["data"]["text"]
    assert 'id: "denny"' in body and marker in body, body[:100]
    image, = run["screenshots"]
    assert image.startswith(origin + "/maxun-run-screenshots/" + run["runId"] + "/")
    saved = api.get(image)
    assert saved.ok and saved.body().startswith(b"\x89PNG\r\n\x1a\n"), saved.status
    state.write_text(json.dumps({"robot": robot, "run": run["runId"], "image": image,
                                  "digest": sha256(saved.body()).hexdigest(), "key": key}))
    print("Verified browser capture, text and Silo image URL")


with sync_playwright() as pw:
    client = pw.request.new_context(base_url=origin)
    check_access(client)
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", service_workers="block")
    context.route("**/*", lambda route: route.continue_() if urlparse(route.request.url).hostname == domain else route.abort())
    page = context.new_page()
    sockets = []
    page.on("websocket", lambda ws: sockets.append(ws.url))
    enter(page)
    if phase == "install":
        run_robot(page.request, client)
    saved = json.loads(state.read_text())
    assert client.get("/api/robots", headers={"X-API-Key": saved["key"]}).ok
    assert client.get(saved["image"], max_redirects=0).status in (301, 302, 303, 307, 308)
    assert sha256(page.request.get(saved["image"]).body()).hexdigest() == saved["digest"]
    page.goto(f"/runs/{saved['robot']}/run/{saved['run']}")
    expect(page.get_by_text("Success", exact=True).first).to_be_visible()
    expect(page.get_by_text(marker, exact=False).first).to_be_visible()
    assert any(url.startswith(f"wss://{domain}:28422/socket.io/") for url in sockets)
    print("Verified saved run and screenshot", phase)
    browser.close()
    client.dispose()
