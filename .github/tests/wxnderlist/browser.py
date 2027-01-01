"""End-to-end installation test on an empty Umbrel host in CI."""
import os
import re
import sys
import uuid
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect


def mask(value):
    print("::add-mask::" + value)
    return value


def result(response):
    assert response.ok, f"Unexpected response status {response.status}"
    return response.json()


def token_headers(response):
    return {"Authorization": "Bearer " + mask(result(response)["token"])}


def verify(page, phase, folder, initial, origin, client):
    new = phase == "install"
    email = "alex@example.com"
    if new:
        page.locator("#wx-owner input[name=name]").fill("Alex Parker")
    else:
        expect(page.locator("#wx-owner input[name=name]")).to_have_count(0)
    page.locator("#wx-owner input[name=email]").fill(email)
    page.locator("#wx-owner input[name=password]").fill(initial)
    page.locator("#wx-owner form button").click()
    page.wait_for_url("**/app**")
    page.locator(".phx-connected #wx-app").wait_for()
    if new:
        page.locator("#new-menu summary").click()
        field = page.locator("#new-list-form input")
        field.fill("Weekend walks")
        field.press("Enter")
        expect(page.locator("h1[id$=list-title]").first).to_have_text("Weekend walks")
        field = page.locator('input[id$="add-title"]').first
        field.fill("Pack a picnic")
        field.press("Enter")
    else:
        page.locator("#sidebar").get_by_text("Weekend walks", exact=True).first.click()
    task = page.locator("li.wx-task").filter(has_text="Pack a picnic").first
    expect(task).to_be_visible()
    task_id = task.get_attribute("data-id")
    list_id = page.locator('#sidebar a[href*="/app/lists/"]').filter(has_text="Weekend walks").first.get_attribute("href").split("/")[-1]
    print("Verified owner access, LiveView, list and task")

    # A device has no Umbrel cookies. Its API session must be authorized separately.
    assert not result(client.get("/api/sign_in/options", max_redirects=0))["new_accounts"]
    assert client.get("/api/v1/user", max_redirects=0).status == 401
    page.goto("/app/settings/account")
    page.locator(".phx-connected #add-device").click()
    code = mask(page.locator("#device-code-value").inner_text().strip())
    headers = token_headers(client.post("/api/sign_in/verify", data={
        "email": email, "code": code, "device": "Integration test"}))
    assert client.get("/api/v1/user", headers=headers).ok
    print("Verified client pairing and authorization")

    content = b"Follow the river"
    saved = folder / "file-id"
    if new:
        upload = result(client.post("/api/v1/files", headers=headers, data={
            "id": str(uuid.uuid4()), "task_id": task_id, "name": "map.txt",
            "content_type": "text/plain", "byte_size": len(content)}))
        info = upload["object"]
        url = mask(upload["upload_url"])
        assert url.startswith(origin + "/stored/")
        assert client.put(url, data=content, headers={"Content-Type": "text/plain"}).ok
        result(client.put("/api/v1/files/" + info["id"], headers=headers,
                          data={"revision": info["revision"], "state": "ready"}))
        saved.write_text(info["id"])
    url = mask(result(client.get("/api/v1/files/" + saved.read_text() + "/download", headers=headers))["url"])
    assert url.startswith(origin + "/stored/")
    assert client.get(url).body() == content
    print("Verified attachment storage and signed transfer over HTTPS")

    page.goto("/app/settings/people")
    page.locator(".phx-connected #nav-add").wait_for()
    if new:
        page.locator("#nav-add").click()
        page.locator("#add-email").fill("bea@example.com")
        page.locator("#add-name").fill("Bea")
        page.locator("#add-person button").click()
        link = mask(page.locator("#person-link-value").input_value())
        assert link.startswith(origin + "/sign_in/")
        data = {"token": mask(urlparse(link).path.split("/")[-1]), "device": "Second user"}
        guest = token_headers(client.post("/api/sign_in/link", data=data))
        assert not client.post("/api/sign_in/link", data=data).ok
        invited = result(client.post("/api/v1/list_memberships", headers=headers, data={
            "list_id": list_id, "email": "bea@example.com", "role": "editor"}))["object"]
        result(client.put("/api/v1/list_memberships/" + invited["id"], headers=guest, data={
            "revision": invited["revision"], "status": "accepted"}))
        tasks = result(client.get("/api/v1/tasks", params={"list_id": list_id}, headers=guest))["objects"]
        assert any(t["id"] == task_id for t in tasks)
        print("Verified one-time sign-in link and shared list access")
    else:
        expect(page.locator("#settings-pane")).to_contain_text("Bea")
        print("Verified people after restart")
    client.dispose()


def main():
    domain, phase, folder = sys.argv[1:]
    if (os.getenv("GITHUB_ACTIONS") != "true" or phase not in ("install", "restart")
            or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain)):
        raise SystemExit(2)
    os.umask(0o077)
    owner = sys.stdin.readline().strip()
    initial = sys.stdin.readline().strip()
    base = "https://" + domain
    origin = base + ":8501"
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US")
        api = ctx.request
        for path in ("/", "/umbrel", "/app"):
            response = api.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
        assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(owner)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        verify(page, phase, Path(folder), initial, origin, pw.request.new_context(base_url=origin))
        browser.close()


if __name__ == "__main__":
    main()
