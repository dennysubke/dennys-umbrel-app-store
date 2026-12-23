"""Verify a private workspace, guest form, upload and export through Umbrel HTTPS."""
import base64
import sys
import time
import uuid
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

PIXEL = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUB"
    "AScY42YAAAAASUVORK5CYII="
)
EMAIL = "forms@example.com"
ANSWER = "Letterpress printing"


def publish(api, headers, workspace):
    image = api.post("/api/upload-file", multipart={
        "file": {"name": "icon.png", "mimeType": "image/png", "buffer": PIXEL}
    }, headers=headers)
    assert image.status == 201, image.status
    asset = api.post("/api/open/forms/assets/upload", headers=headers,
                     data={"url": "icon_" + image.json()["uuid"] + ".png"})
    assert asset.ok, asset.status
    field = {"id": str(uuid.uuid4()), "type": "text", "name": "Topic",
             "placeholder": "Workshop idea", "required": True, "hidden": False}
    form = {
        "title": "Workshop ideas", "workspace_id": workspace, "visibility": "public",
        "language": "en", "theme": "default", "presentation_style": "classic",
        "size": "md", "width": "centered", "border_radius": "small",
        "dark_mode": "light", "color": "#2563eb", "uppercase_labels": False,
        "no_branding": False, "transparent_background": False,
        "logo_picture": asset.json()["url"], "properties": [field],
        "submit_button_text": "Send idea", "submitted_text": "<p>Idea received</p>",
    }
    res = api.post("/api/open/forms", headers=headers, data=form)
    assert res.ok, res.status
    return res.json()["form"]


def verify(page, guest, origin, password, first):
    api = page.request
    flags = api.get("/api/content/feature-flags").json()
    assert flags["setup_required"] == first and flags["self_hosted"]
    assert flags["version"].lstrip("v") == "2.9.0"
    if first:
        page.goto("/setup", wait_until="networkidle")
        expect(page.get_by_text("Create account", exact=True).first).to_be_visible()
        for name, value in [("name", "Taylor"), ("email", EMAIL), ("password", password),
                            ("password_confirmation", password)]:
            page.locator(f'[name="{name}"]').first.fill(value)
        page.locator('button[type="submit"]').first.click()
        page.wait_for_url("**/home")
        expect(page.get_by_text("Create Form", exact=True).first).to_be_visible()
        print("Created the first account in Chromium")
    session = api.post("/api/login", data={"email": EMAIL, "password": password},
                       headers={"Accept": "application/json"})
    assert session.ok, session.status
    headers = {"Authorization": "Bearer " + session.json()["token"], "Accept": "application/json"}
    workspaces = api.get("/api/open/workspaces", headers=headers).json()
    workspace = workspaces[0]["id"]
    if first:
        form = publish(api, headers, workspace)
    else:
        forms = api.get("/api/open/forms", headers=headers).json()
        if isinstance(forms, dict):
            forms = forms["data"]
        slug = forms[0]["slug"]
        form = api.get("/api/open/forms/" + slug, headers=headers).json()
    assert form["title"] == "Workshop ideas"
    assert form["logo_picture"].startswith(origin + "/forms/assets/")
    assert guest.request.get(urlsplit(form["logo_picture"]).path).body() == PIXEL
    guest.goto("/forms/" + form["slug"], wait_until="networkidle")
    expect(guest.get_by_placeholder("Workshop idea")).to_be_visible()
    if first:
        guest.get_by_placeholder("Workshop idea").fill(ANSWER)
        guest.get_by_role("button", name="Send idea").first.click()
        expect(guest.get_by_text("Idea received").first).to_be_visible()
        print("Guest submitted a response without an account")
    path = "/api/open/forms/" + str(form["id"]) + "/submissions"
    field = form["properties"][0]["id"]
    for _ in range(45):
        rows = api.get(path, headers=headers).json()["data"]
        if rows:
            break
        time.sleep(1)
    assert len(rows) == 1 and rows[0]["data"][field] == ANSWER
    export = api.post(path + "/export", headers=headers, data={"columns": {field: True}, "format": "csv"})
    assert export.ok and ANSWER in export.text(), export.status
    print("Verified the saved file, response table and CSV export")


def main():
    domain, phase = sys.argv[1:]
    base = f"https://{domain}"
    origin = base + ":28417"
    owner, password = [sys.stdin.readline().strip() for _ in range(2)]
    expect.set_options(timeout=40000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False, args=["--no-proxy-server"])
        admin, guest = [browser.new_page(base_url=origin, locale="en-US") for _ in range(2)]
        for page in [admin, guest]:
            page.set_default_timeout(40000)
            page.route("**/*", lambda r: r.continue_() if urlsplit(r.request.url).hostname == domain else r.abort())
        for path in ["/", "/setup", "/api/register", "/api/open/workspaces", "/api/open/forms/1/submissions"]:
            res = guest.request.get(path, max_redirects=0)
            assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], path
        assert admin.request.post(base + "/trpc/user.login", data={"password": owner},
                                  headers={"Origin": base}).ok
        admin.goto("/", wait_until="networkidle")
        if "/app-auth" in admin.url:
            admin.locator('input[type="password"]').fill(owner)
            admin.get_by_role("button", name="Open OpnForm").click()
            admin.wait_for_url(origin + "/**")
        assert admin.evaluate("window.isSecureContext && location.origin") == origin
        assert admin.request.get("/api/healthcheck").json()["status"] == "ok"
        verify(admin, guest, origin, password, phase == "install")
        browser.close()


if __name__ == "__main__":
    main()
