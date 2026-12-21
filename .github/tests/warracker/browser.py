"""Exercise Warracker through the Umbrel HTTPS proxy on a disposable host."""
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright


domain, phase, directory = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:53845"
owner, password = sys.stdin.read().splitlines()
fixture = Path(directory)
product = "Umbrel Desk Lamp"
expect.set_options(timeout=30000)


def checked(response):
    assert response.ok, (response.url, response.status)
    return response


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin)
    api = context.request
    for route in ["/", "/register.html", "/api/warranties"]:
        res = api.get(route, max_redirects=0)
        assert res.status in (301, 302, 303, 307, 308) and "/app-auth" in res.headers["location"], route
    checked(api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}))
    assert checked(api.get("/api/health")).json()["status"] == "ok"

    page = context.new_page()
    page.goto("/", wait_until="commit")
    expect(page.locator("#loginForm")).to_be_visible()
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    if phase == "install":
        page.locator('a[href="register.html"]').first.click()
        page.locator("#email").fill("owner@example.com")
        page.locator("#confirmPassword").fill(password)
    page.locator("#username").fill("tester")
    page.locator("#password").fill(password)
    page.locator('form button[type="submit"]').first.click()
    page.wait_for_url("**/index.html", wait_until="domcontentloaded")
    headers = {"Authorization": "Bearer " + page.evaluate("localStorage.auth_token")}

    def get(path):
        return checked(api.get("/api/" + path, headers=headers))

    user = get("auth/validate-token").json()["user"]
    assert user["is_admin"] and user["is_owner"]
    if phase == "install":
        ocr = get("warranties/ocr/status").json()
        assert ocr["available"] and ocr["pdf_supported"]
        assert {"eng", "deu"} <= set(ocr["languages"])
        receipt = context.new_page()
        receipt.set_content("<h1>Invoice</h1><h2>Umbrel Desk Lamp</h2><p>Total EUR 39.95</p>")
        pdf = receipt.pdf(path=fixture / "invoice.pdf", format="A5")
        receipt.close()
        upload = {"name": "invoice.pdf", "mimeType": "application/pdf", "buffer": pdf}
        scan = checked(api.post("/api/warranties/ocr/invoice", headers=headers,
                                multipart={"invoice": upload}, timeout=90000)).json()
        assert scan["pages_scanned"] == 1 and "lamp" in scan["text"].lower()
        print("Verified local PDF receipt scanning")
        created = checked(api.post("/api/warranties", headers=headers, multipart={
            "product_name": product, "purchase_date": "2026-01-15",
            "warranty_duration_years": "3", "invoice": upload,
        }))
        (fixture / "id").write_text(str(created.json()["id"]))
        page.reload(wait_until="domcontentloaded")

    expect(page.locator("#warrantiesList")).to_contain_text(product)
    wid = (fixture / "id").read_text()
    record = get(f"warranties/{wid}").json()
    assert record["product_name"] == product
    assert record["expiration_date"].startswith("2029-01-15")
    assert get("files/" + record["invoice_path"]).body() == (fixture / "invoice.pdf").read_bytes()
    qr = get(f"warranties/{wid}/qr")
    assert qr.headers["content-type"].startswith("image/png")
    assert qr.headers["x-warracker-deep-link"] == f"{origin}/index.html?warranty={wid}"
    print("Verified HTTPS, owner login, warranty, original receipt and QR target after", phase)
    browser.close()
