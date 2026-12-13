"""Install and restart checks through the HTTPS endpoint used by members."""
import io
import sys
import zipfile

from playwright.sync_api import sync_playwright

origin = f"https://{sys.argv[1]}:8991"
install = sys.argv[2] == "install"
initial = sys.stdin.read()
changed = "Test-Harbour-Inventory-46!"
document = b"Workshop manual\n" * 80000  # Exercise multipart uploads above nginx's 1 MiB default.


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    assert api.get("/api/login-config/").json()["allow_signup"] is False
    assert api.get("/api/inventories/").status in (401, 403)

    page = context.new_page()
    page.set_default_timeout(30000)
    page.goto("/")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator("#identifier").fill("admin")
    page.locator("#password").fill(initial if install else changed)
    with page.expect_response(origin + "/api/login/") as login:
        page.locator('form button[type="submit"]').click()
    assert login.value.ok and login.value.json()["user"]["require_reset"] == install
    if install:
        page.locator("#username").fill("admin")
        page.locator("#new-password").fill(changed)
        page.locator("#confirm-password").fill(changed)
        with page.expect_response(origin + "/api/credentials/reset/") as reset:
            page.locator('form button[type="submit"]').click()
        assert reset.value.ok, reset.value.status
    page.wait_for_url(origin + "/app/dashboard")
    page.get_by_placeholder("Search your items...").wait_for()
    cookies = {c["name"]: c for c in context.cookies()}
    session = cookies["__Host-denny-openinvento"]
    assert session["secure"] and session["httpOnly"]
    headers = {"Origin": origin, "X-CSRFToken": cookies["csrftoken"]["value"]}
    assert api.get("/api/codes/qr-settings/").json() == {"include_url": True, "base_url": origin}
    inventory, = api.get("/api/inventories/").json()
    inv = inventory["uuid"]

    def add(kind, name, **fields):
        res = api.post("/api/entries/", headers=headers,
                       data={"inventory": inv, "type": kind, "name": name, **fields})
        assert res.status == 201, res.status
        return res.json()["uuid"]

    if install:
        area = add("area", "Workshop")
        box = add("box", "Shelf bin", parent=area)
        item = add("article", "Green cable", parent=box, quantity=3, stock_tracking=True)
        upload = api.post("/api/article-attachments/?entry=" + item, headers=headers,
                          multipart={"file": {"name": "manual.txt", "mimeType": "text/plain", "buffer": document}})
        assert upload.status == 201, upload.status
        pdf = api.post("/api/codes/pdf/", headers=headers, data={"uuids": [item], "code_type": "qr"})
        assert pdf.ok and pdf.body().startswith(b"%PDF-")
    entry, = api.get("/api/search/", params={"q": "cable", "inventory": inv}).json()
    assert entry["quantity"] == 3 and entry["label_code"] and entry["stock_tracking"]
    item = entry["uuid"]
    lookup = api.post("/api/codes/lookup/", headers=headers, data={"label_code": entry["label_code"]})
    assert lookup.json()["matches"][0]["uuid"] == item
    attachment, = api.get("/api/article-attachments/?entry=" + item).json()
    assert api.get(attachment["url"]).body() == document
    guest = browser.new_context(base_url=origin)
    assert guest.request.get(attachment["url"]).status in (401, 403)
    export = api.get(f"/api/inventories/{inv}/export/")
    with zipfile.ZipFile(io.BytesIO(export.body())) as archive:
        assert any(b"Green cable" in archive.read(name) for name in archive.namelist() if name.endswith(".csv"))
    print("Verified login, inventory, label, file access and CSV export after", sys.argv[2])
    browser.close()
