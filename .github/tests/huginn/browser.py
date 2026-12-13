"""Exercise the actual dashboard, a local event chain and a webhook over trusted HTTPS."""
import secrets
import sys
import time
from playwright.sync_api import expect, sync_playwright

origin = f"https://{sys.argv[1]}:8988"
install = sys.argv[2] == "install"
initial = sys.stdin.read()
changed = "disposable-owner-password-for-ci"
message = "Coffee grinder is on sale for 39."

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(locale="en-US", base_url=origin)
    page = context.new_page()
    page.goto("/agents")
    expect(page.locator("#user_login")).to_be_visible()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.fill("#user_login", "admin")
    page.fill("#user_password", initial if install else changed)
    page.locator("#user_password").press("Enter")
    expect(page.get_by_text("Your Agents", exact=True)).to_be_visible()
    assert any(c["name"] == "_denny_huginn_session" and c["secure"] and c["httpOnly"]
               for c in context.cookies())
    assert "strict-transport-security" not in context.request.get("/agents").headers
    expect(page.get_by_role("link", name="Sample price", exact=True)).to_have_count(1)
    expect(page.get_by_role("link", name="Under 50", exact=True)).to_have_count(1)
    if install:
        print("Signed in. Testing the starter scenario.", flush=True)
        page.get_by_role("link", name="Sample price", exact=True).click()
        page.locator("#create-event-form input[type=submit]").click()
        expect(page.locator("#event-creation-status")).to_have_text("Success!")
        for attempt in range(35):
            page.goto("/events")
            if message in page.locator("body").inner_text():
                break
            time.sleep(2)
        expect(page.locator("td.payload").filter(has_text=message)).to_have_count(1)
        page.goto("/diagram")
        expect(page.locator(".digraph svg").first).to_be_visible()

        print("Worker and graph verified. Testing a new webhook with an anonymous client.", flush=True)
        token = secrets.token_hex(24)
        result = context.request.post("/agents.json", data={"agent": {
            "type": "Agents::WebhookAgent", "name": "Local webhook",
            "options": {"secret": token, "payload_path": "$", "expected_receive_period_in_days": "1"}
        }}, headers={"X-CSRF-Token": page.locator('meta[name="csrf-token"]').get_attribute("content"),
                     "Origin": origin})
        assert result.status == 200, result.status
        agent = result.json()
        endpoint = f"/users/{agent['user_id']}/web_requests/{agent['id']}/"
        client = pw.request.new_context(base_url=origin)
        assert client.post(endpoint + "wrong", data={"item": "invalid"}).status == 401
        assert client.post(endpoint + token, data={"item": "local-delivery"}).status == 201
        client.dispose()

        page.goto("/users/edit")
        form = page.locator('form:has(input[name="user[password_confirmation]"])')
        form.locator('input[name="user[current_password]"]').fill(initial)
        form.locator('input[name="user[password]"]').fill(changed)
        form.locator('input[name="user[password_confirmation]"]').fill(changed)
        form.locator('input[type="submit"]').click()
        page.wait_for_url(lambda url: "/users" not in url)
    page.goto("/events")
    expect(page.locator("td.payload").filter(has_text=message)).to_have_count(1)
    expect(page.locator("td.payload").filter(has_text="local-delivery")).to_have_count(1)
    expect(page.locator("td.payload")).to_have_count(3)
    browser.close()
    print("Verified HTTPS login, agents and event data after", sys.argv[2])
