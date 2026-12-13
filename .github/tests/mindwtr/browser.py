"""Use the logged-in PWA and a separate, cookie-free sync client on one origin."""
import sys
import time

from playwright.sync_api import expect, sync_playwright

dashboard = f"https://{sys.argv[1]}"
origin = f"{dashboard}:8978"
stage = sys.argv[2]
token = sys.stdin.read()
file_path = "/v1/attachments/itinerary.txt"
contents = b"Departure at 09:00\n" * 65000
first, second = "Check the tide chart", "Book the ferry"

expect.set_options(timeout=15000)
with sync_playwright() as pw:
    native = pw.request.new_context(base_url=origin, extra_http_headers={"Authorization": f"Bearer {token}"})
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    assert client.get("/", max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    assert client.get("/v1/data", max_redirects=0).status == 401
    assert client.get(file_path, headers={"Authorization": "Bearer " + "x" * 40}).status == 401
    assert client.post(dashboard + "/trpc/user.login", data={"password": "disposable-mindwtr-host"},
                       headers={"Origin": dashboard}).ok
    assert client.get("/v1/data").status == 401
    assert client.get("/runtime-config.json").json() == {}
    assert token not in client.get("/").text()
    if stage == "install":
        task = native.post("/v1/tasks", data={"input": first})
        assert task.ok and task.json()["task"]["title"] == first
        assert native.put(file_path, data=contents).ok
    response = native.get("/v1/data")
    assert response.ok and response.headers["access-control-allow-origin"] == origin
    assert first in [task["title"] for task in response.json()["tasks"]]
    assert native.get(file_path).body() == contents
    if stage == "settings":
        assert native.put("/v1/attachments/over-limit.txt", data=b"x" * 5000001).status == 413
        assert native.get("/v1/attachments/over-limit.txt").status == 404

    page = context.new_page()
    page.goto("/")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.get_by_text("Set up sync", exact=True).click()
    page.get_by_text("Self-hosted", exact=True).click()
    expect(page.get_by_placeholder("https://example.com", exact=True)).to_have_value(origin)
    page.locator('input[type="password"]').fill(token)
    page.get_by_role("button", name="Save Self-Hosted", exact=True).click()
    expect(page.get_by_text("Sync completed", exact=True).first).to_be_visible(timeout=30000)
    page.get_by_text("Inbox", exact=True).first.click()
    expect(page.get_by_text(first, exact=True)).to_be_visible()
    if stage == "install":
        field = page.locator('input[aria-label="Add Task"]')
        field.fill(second)
        field.press("Enter")
    expect(page.get_by_text(second, exact=True)).to_be_visible()
    for _ in range(30):
        if second in [t["title"] for t in native.get("/v1/data").json()["tasks"]]:
            break
        time.sleep(1)
    else:
        raise AssertionError("Browser changes did not reach Cloud")

    if stage == "install":
        page.wait_for_function("() => !!navigator.serviceWorker.controller")
        page.reload()
        expect(page.get_by_text(second, exact=True)).to_be_visible()
        page.wait_for_load_state("networkidle")
        context.set_offline(True)
        page.reload()
        expect(page.get_by_text(second, exact=True)).to_be_visible()

    browser.close()
    native.dispose()
    print("Verified sync and attachments", stage)
