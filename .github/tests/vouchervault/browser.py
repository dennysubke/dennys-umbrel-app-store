"""Use an isolated browser and synthetic data on the disposable Umbrel host."""
import re
import sys
from base64 import b64decode
from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28384"
owner, initial, changed = (sys.stdin.readline().strip() for _ in range(3))
card = "Bookshop gift card"
# A one-pixel PNG serves as the test attachment.
attachment = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
expect.set_options(timeout=30000)


def login(page, password):
    page.goto("/en/accounts/login/", wait_until="domcontentloaded")
    page.locator("#username").fill("admin")
    page.locator("#password").fill(password)
    page.locator('form[method="post"] button[type="submit"]').click()
    expect(page.locator('input[name="query"]')).to_be_attached()


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ["/", "/en/", "/en/admin/", "/en/api/get/stats"]:
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/en/ping/").status == 204
    page = context.new_page()
    page.route(re.compile(r"^https://(fonts\.(googleapis|gstatic)\.com|img\.logo\.dev)/"), lambda route: route.abort())
    login(page, initial if phase == "create" else changed)
    assert any(c["name"] == "VVSESS" and c["secure"] for c in context.cookies())
    if phase == "create":
        page.goto("/en/items/create/", wait_until="domcontentloaded")
        page.locator("#type").select_option("giftcard")
        page.locator("#name").fill(card)
        page.locator("#issuer").fill("Bookshop")
        page.locator("#redeem_code").fill("DEMO-BOOKS-25")
        page.locator("#code_type").select_option("qrcode")
        page.locator("#issue_date").fill("2026-01-01")
        page.locator("#value").fill("25.00")
        page.locator("#currency").select_option("EUR")
        page.locator("#file").set_input_files({"name": "receipt.png", "mimeType": "image/png", "buffer": attachment})
        page.locator('#myform button[type="submit"]').click()
    page.locator("a.item-card-link").filter(has_text=card).click()
    expect(page.locator(".item-title")).to_have_text(card)
    expect(page.locator("#qr-code")).to_have_attribute("src", re.compile("^data:image/png;base64,.{100,}"))
    if phase == "create":
        page.locator(".transaction-form #description").fill("Paperback")
        page.locator(".transaction-form #value").fill("-7.50")
        page.locator('.transaction-form button[type="submit"]').click()
    expect(page.locator(".transaction-table")).to_contain_text("Paperback")
    expect(page.locator(".transaction-total")).to_contain_text("17.50 EUR")
    download = api.get(page.locator("a.file-btn").get_attribute("href"))
    assert download.ok and download.body() == attachment
    if phase == "create":
        page.goto("/en/accounts/password_change/", wait_until="domcontentloaded")
        page.locator("#id_old_password").fill(initial)
        page.locator("#id_new_password1").fill(changed)
        page.locator("#id_new_password2").fill(changed)
        page.locator('#passwordChangeForm button[type="submit"]').click()
        expect(page).to_have_url(re.compile(r"/password_change/done/"))
    print(f"Verified the {phase} phase through the Umbrel HTTPS proxy")
    browser.close()
