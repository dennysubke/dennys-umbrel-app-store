"""Exercise the private app via the Umbrel HTTPS gateway with disposable local data."""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

domain, stage, fixture = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18954"
password, owner_password = sys.stdin.read().splitlines()
fixture = Path(fixture) / "shop.json"
expect.set_options(timeout=30000)
auth = {"Origin": origin}
owner = {"email": "owner@example.org", "password": owner_password}

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/api/setup", "/api/products", "/widget.js", "/webhooks/store", "/uploads/a"]:
        response = client.get(route, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], route
    assert client.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
    assert client.get("/ready").json()["worker"]
    page = context.new_page()
    if stage == "install":
        assert client.get("/api/setup").json()["claim"] == "email"
        other = dict(owner, name="Other User", email="other@example.org")
        assert client.post("/api/auth/sign-up/email", data=other, headers=auth).status == 403
        page.goto("/onboarding?step=you")
        expect(page.get_by_role("button", name="Create account")).to_be_visible()
        page.get_by_label("Your name", exact=True).fill("Test Owner")
        page.locator('input[type="email"]').fill(owner["email"])
        page.locator('input[type="password"]').fill(owner_password)
        page.get_by_role("button", name="Create account").click()
        expect(page.get_by_label("Shop name", exact=True)).to_be_visible()
        assert client.get("/api/setup").json()["needsSetup"] is False
        assert client.post("/api/auth/sign-up/email", data=other, headers=auth).status == 403
        item = {"name": "Dune mug", "currency": "EUR", "variants": [{"label": "Sand", "price": 24, "stock": 7}]}
        assert client.post("/api/products", data=item, headers=auth).ok
        image = page.screenshot()
        upload = client.post("/api/uploads", multipart={"file": {
            "name": "sample.png", "mimeType": "image/png", "buffer": image}}, headers=auth)
        assert upload.status == 201
        widget = client.post("/api/inboxes/widget", data={"name": "Test shop"}, headers=auth)
        assert widget.status == 201
        inbox = widget.json()
        assert client.patch("/api/inboxes/" + inbox["id"], data={"aiEnabled": False}, headers=auth).ok
        api = "/api/widget/" + inbox["externalAccountId"]
        token = client.post(api + "/session", data={}, headers=auth).json()["token"]
        visitor = {"Authorization": "Bearer " + token, **auth}
        message = {"text": "Do you have a Dune mug?", "images": [], "visitor": {"name": "Visitor"}}
        assert client.post(api + "/messages", headers=visitor, data=message).status == 202
        fixture.write_text(json.dumps({"api": api, "token": token, "upload": upload.json()["path"]}))
    else:
        assert client.post("/api/auth/sign-in/email", data=owner, headers=auth).ok
        page.goto("/onboarding?step=shop")
        expect(page.get_by_label("Shop name", exact=True)).to_be_visible()
    saved = json.loads(fixture.read_text())
    assert any(p["name"] == "Dune mug" and p["variants"][0]["stock"] == 7 for p in client.get("/api/products").json())
    assert client.get(saved["upload"]).body().startswith(b"\x89PNG")
    visitor = {"Authorization": "Bearer " + saved["token"], **auth}
    for _ in range(45):
        messages = client.get(saved["api"] + "/messages", headers=visitor).json()
        if any(m["content"] == "Do you have a Dune mug?" for m in messages):
            break
        time.sleep(2)
    else:
        raise AssertionError("The worker did not deliver the widget message")
    assert client.get("/api/shops").json()["shops"][0]["role"] == "owner"
    print("Verified HTTPS login, owner, product, upload and worker delivery", stage)
    browser.close()
