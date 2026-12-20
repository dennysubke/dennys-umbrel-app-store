"""Use an isolated Umbrel account and Snipe-IT's own browser session."""
import sys

from playwright.sync_api import sync_playwright


domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:18524"
owner, admin = sys.stdin.read().splitlines()


def open_page(path):
    response = page.goto(path, wait_until="domcontentloaded")
    assert response.ok, (path, response.status)
    assert page.evaluate("window.isSecureContext && location.origin") == origin


def advance(selector):
    with page.expect_navigation(wait_until="domcontentloaded", timeout=90000) as navigation:
        page.locator(selector).click()
    assert navigation.value.ok, (selector, navigation.value.status)


def api(path, **kwargs):
    method = "POST" if kwargs else "GET"
    response = context.request.fetch(
        "/api/v1/" + path, method=method, headers=headers, max_redirects=0, **kwargs
    )
    assert response.ok, (path, response.status)
    result = response.json()
    if method == "POST":
        assert result["status"] == "success", (path, result.get("status"))
        return result.get("payload")
    return result


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    for route in ["/", "/setup", "/setup/user", "/api/v1/hardware", "/uploads/default.png"]:
        status = context.request.get(route, max_redirects=0).status
        assert status in (302, 303, 307, 308, 401, 403), (route, status)
    assert context.request.post(base + "/trpc/user.login", data={"password": owner},
                                headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(60000)
    assert context.request.get("/.env", max_redirects=0).status == 403
    assert context.request.get("/health").json()["status"] == "ok"
    print("Verified HTTPS, Umbrel login, config access restrictions and health")
    open_page("/")
    if phase == "install":
        assert page.url == origin + "/setup", page.url
        assert "v8.8.6" in page.locator("body").inner_text()
        # The container may not resolve the LAN .local name for its own config
        # probe. Check the real public URL above, even if the probe reports success.
        issues = page.locator("tr.danger td:first-child, tr.warning td:first-child").all_inner_texts()
        assert all(issue.strip() == "Config File" for issue in issues), issues
        print("Setup preflight warnings", issues)
        advance('form[action$="/setup/migrate"] button')
        advance('a.btn[href$="/setup/user"]')
        for name, value in {
            "site_name": "Equipment Room", "first_name": "Test", "last_name": "Owner",
            "email": "owner@example.org", "username": "keeper",
            "password": admin, "password_confirmation": admin, "default_currency": "EUR",
        }.items():
            page.fill(f'input[name="{name}"]', value)
        advance(".box-footer button.btn-primary")
        # Once the administrator exists, CheckForSetup redirects /setup/done to the dashboard.
        assert page.url == origin + "/", page.url
        open_page("/")
        print("Administrator created through the setup wizard")
    else:
        page.fill('input[name="username"]', "keeper")
        page.fill('input[name="password"]', admin)
        advance('#submit')
        assert not page.url.endswith("/login")
        print("Signed in again after restart")

    headers = {
        "Accept": "application/json",
        "Origin": origin,
        "X-CSRF-TOKEN": page.locator('meta[name="csrf-token"]').get_attribute("content"),
    }
    assert any(c["name"] == "denny_snipeit_session" and c["secure"] for c in context.cookies())
    account = api("users/me")
    assert account["username"] == "keeper"
    tag = "UMBREL-1001"
    if phase == "install":
        category = api("categories", data={"name": "Laptops", "category_type": "asset"})
        model = api("models", data={"name": "Test laptop", "category_id": category["id"]})
        status_id = next(s["id"] for s in api("statuslabels")["rows"] if s["type"] == "deployable")
        image = context.request.get("/img/default.png")
        assert image.ok
        asset = api("hardware", multipart={
            "asset_tag": tag, "serial": "SNIPE-2026", "name": "Lab laptop",
            "model_id": str(model["id"]), "status_id": str(status_id),
            "image": {"name": "lab.png", "mimeType": "image/png", "buffer": image.body()},
        })
        api(f'hardware/{asset["id"]}/checkout', data={
            "checkout_to_type": "user", "assigned_user": account["id"],
            "note": "Issued for the test",
        })
        print("Created a category, model and laptop with an image, then checked it out")

    [item] = api("hardware?search=" + tag)["rows"]
    assert item["serial"] == "SNIPE-2026" and item["assigned_to"]["username"] == "keeper"
    assert item["image"].startswith(origin + "/uploads/assets/")
    upload = context.request.get(item["image"], max_redirects=0)
    assert upload.ok and upload.headers["content-type"].startswith("image/")
    print("Verified the asset tag, serial, assignment and image after", phase)
    open_page(f'/hardware/{item["id"]}')
    assert tag in page.locator("body").inner_text()
    if phase == "restart":
        api(f'hardware/{item["id"]}/checkin', data={"note": "Returned after the restart"})
        assert api(f'hardware/{item["id"]}')["assigned_to"] is None
        print("Confirmed persistent inventory, assignment and upload, then checked the laptop in")
    browser.close()
