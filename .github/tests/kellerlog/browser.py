"""Use an isolated Umbrel, a sample cellar and a simulated camera."""
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

origin = os.environ["KELLERLOG_ORIGIN"]
dashboard = os.getenv("KELLERLOG_DASHBOARD")
first_run = sys.argv[1] == "install"
changed = "new-password-only-for-disposable-umbrel"
password = Path(os.environ["KELLERLOG_PASSWORD_FILE"]).read_text().strip() if first_run else changed
name = "Hillside Riesling"
code = "4006381333931"

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"),
                                 args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    context = browser.new_context(locale="en-US", permissions=["camera"])
    client = context.request
    if dashboard:
        for path in ("/", "/kiosk", "/api/wines"):
            assert client.get(origin + path, max_redirects=0).status == 302
        assert client.post(dashboard + "/trpc/user.login",
                           data={"password": "disposable-kellerlog-host"},
                           headers={"Origin": dashboard}).ok

    api = origin + "/api/"
    assert client.post(api + "wines", data={"name": name}).status == 401
    assert client.put(api + "wines/batch", data={"ids": [1], "updates": {"location": "A"}}).status == 401
    page = context.new_page()
    page.goto(origin + "/")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(password)
    page.locator("#password").press("Enter")
    inventory = page.get_by_role("button", name="Inventory Mode", exact=True)
    expect(inventory).to_be_visible(timeout=15000)
    assert page.evaluate("window.isSecureContext && !!navigator.mediaDevices")
    auth = page.evaluate("JSON.parse(localStorage.getItem('kellerlog_auth'))")
    assert auth["role"] == "admin"
    headers = {"Authorization": "Bearer " + auth["token"]}
    if first_run:
        # A separate tab sees changes via the event stream without reloading.
        menu = context.new_page()
        with menu.expect_response("**/api/events"):
            menu.goto(origin + "/kiosk")
        logo = client.get(origin + "/logo/kellerlog-icon-128.png").body()
        photo = client.post(api + "upload", headers=headers, multipart={
            "file": {"name": "label.png", "mimeType": "image/png", "buffer": logo}
        }).json()["url"]
        ids = []
        for wine in ({"name": name, "type": "white", "barcode": code, "image_url": photo},
                     {"name": "Garden Merlot", "type": "red"}):
            result = client.post(api + "wines", data={**wine, "quantity": 3}, headers=headers)
            assert result.ok
            ids.append(result.json()["id"])
        expect(menu.get_by_text(name, exact=True)).to_be_visible(timeout=15000)
        menu.close()
        page.bring_to_front()
        batch = client.put(api + "wines/batch", headers=headers,
                           data={"ids": ids, "updates": {"location": "Rack B"}})
        assert batch.json() == {"updated": 2}

    wines = client.get(api + "wines", headers=headers).json()
    assert len(wines) == 2 and all(w["location"] == "Rack B" for w in wines)
    entry = client.get(api + "lookup/" + code, headers=headers).json()
    assert entry["name"] == name and entry["quantity"] == (3 if first_run else 4)
    assert client.get(origin + entry["image_url"]).body() == client.get(origin + "/logo/kellerlog-icon-128.png").body()
    card = page.locator("article").filter(has_text=name)
    expect(card).to_be_visible(timeout=15000)
    card.locator(".card-image").click()
    expect(page.locator("#wine-detail-title")).to_have_text(name)
    page.keyboard.press("Escape")
    inventory.click()
    expect(card.locator(".inv-qty")).to_have_text(str(entry["quantity"]))
    if first_run:
        with page.expect_response(lambda r: r.request.method == "PUT" and "/api/wines/" in r.url) as saved:
            card.locator(".inv-plus").click()
        assert saved.value.json()["quantity"] == 4
        page.locator(".fab-scan").click()
        expect(page.locator("video")).to_be_visible()
        expect(page.locator("video")).not_to_have_js_property("videoWidth", 0, timeout=15000)
        page.keyboard.press("Escape")
        assert client.put(api + "auth/users/" + str(auth["id"]),
                          headers=headers, data={"password": changed}).ok
    else:
        exported = client.get(api + "export/json", headers=headers).json()
        assert any(w["barcode"] == code and w["quantity"] == 4 for w in exported)
    print("Verified KellerLog", sys.argv[1])
    browser.close()
