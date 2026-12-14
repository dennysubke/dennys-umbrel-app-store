"""Use only ephemeral credentials, a synthetic PDF and a local signing link."""
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

domain, phase, folder = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:8868"
root = Path(folder)
initial = (root / "initial").read_text()
changed = (root / "changed").read_text()
install = phase == "install"
owner = "owner@documenso.invalid"
title = "Approval.pdf"
recipient = "reader@example.com"
expect.set_options(timeout=30000)


def authenticated_browser(browser):
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1500, "height": 780})
    api = context.request
    assert api.get("/api/health", max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    assert api.post(base + "/trpc/user.login", data={"password": (root / "owner").read_text()},
                    headers={"Origin": base}).ok
    status = api.get("/api/health").json()
    assert status["status"] == "ok" and status["checks"]["certificate"]["status"] == "ok"
    return context


def sign_and_download(browser, page):
    # Generate a single page in memory. All input and recipients are synthetic.
    sample = page.context.new_page()
    sample.set_content("<h1>Test approval</h1><p>Disposable installation fixture</p>")
    pdf = sample.pdf(width="800px", height="620px")
    sample.close()
    page.locator("input[type=file]").first.set_input_files(
        {"name": title, "mimeType": "application/pdf", "buffer": pdf})
    page.wait_for_url("**/edit*")
    page.locator("input[type=email]").fill(recipient)
    page.locator('[name="signers.0.name"]').fill("Test Reader")
    page.get_by_text("Document Settings", exact=True).first.click()
    page.get_by_test_id("documentDistributionMethodSelectValue").click()
    page.get_by_role("option", name="None", exact=True).click()
    page.get_by_role("button", name="Update", exact=True).click()
    page.get_by_test_id("envelope-editor-step-addFields").click()
    canvas = page.locator(".konvajs-content canvas").first
    expect(canvas).to_be_visible()
    page.get_by_text("Signature", exact=True).first.click()
    canvas.click(position={"x": 275, "y": 260})
    expect(page.get_by_text("1 Field", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    page.get_by_text("Send Document", exact=True).first.click()
    page.get_by_role("button", name="Generate Links").click()
    expect(page.get_by_text("Document pending", exact=True)).to_be_visible()
    row = page.locator("li").filter(has_text=recipient).last
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    row.get_by_role("button").last.click()
    page.wait_for_function("async () => (await navigator.clipboard.readText()).includes('/sign/')")
    link = page.evaluate("navigator.clipboard.readText()")
    assert link.startswith(origin + "/sign/")
    # The second visitor has an Umbrel login but no Documenso cookie.
    other = authenticated_browser(browser)
    signer = other.new_page()
    signer.goto(link, wait_until="domcontentloaded")
    expect(signer.get_by_text("Next Field", exact=True).first).to_be_visible()
    signer.locator(".konvajs-content canvas").first.click(position={"x": 275, "y": 260})
    signer.get_by_text("Type", exact=True).click()
    signer.get_by_role("button", name="Sign", exact=True).click()
    signer.get_by_role("button", name="Complete", exact=True).first.click()
    signer.get_by_role("dialog").get_by_role("button", name="Sign", exact=True).click()
    expect(signer.get_by_text("Document Signed", exact=True).first).to_be_visible()
    other.close()
    # Wait for the background job and hydration. Do not poll an unhydrated page.
    for _ in range(4):
        time.sleep(3)
        page.reload(wait_until="domcontentloaded")
        try:
            expect(page.get_by_text("Document completed", exact=True).first).to_be_visible(timeout=9000)
            break
        except AssertionError:
            continue
    page.get_by_text("Download", exact=True).first.click()
    with page.expect_download() as downloaded:
        page.get_by_role("dialog").get_by_text("Signed", exact=True).click()
    downloaded.value.save_as(root / "signed.pdf")
    print("Signed and downloaded the test PDF with a separate recipient session.", flush=True)


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = authenticated_browser(browser)
    api = ctx.request
    same = {"Origin": origin}
    route = "/api/auth/email-password/"
    assert api.post(route + "signup", headers=same, data={"email": "test@example.com",
                    "password": changed, "name": "Test"}).status == 400
    page = ctx.new_page()
    page.goto("/", wait_until="domcontentloaded")
    email = page.locator("input[name=email]")
    expect(email).to_be_visible()
    page.wait_for_load_state("networkidle")
    email.fill(owner)
    page.locator("input[name=password]").fill(initial if install else changed)
    page.get_by_role("button", name="Sign In", exact=True).click()
    page.wait_for_url("**/documents")
    expect(page.get_by_text("Upload Document", exact=True).first).to_be_visible()
    assert any(c["name"].endswith("sessionId") and c["httpOnly"] and c["secure"] for c in ctx.cookies())
    if install:
        sign_and_download(browser, page)
        assert api.post(route + "update-password", headers=same,
                        data={"currentPassword": initial, "password": changed}).ok
    else:
        expect(page.get_by_text(title, exact=True).first).to_be_visible()
        # Upstream reports invalid credentials with a structured error. Check
        # the rejection reason so unrelated server failures cannot pass here.
        rejected = api.post(route + "authorize", headers=same, data={
            "email": owner, "password": initial,
            "csrfToken": api.get("/api/auth/csrf").json()["csrfToken"],
        })
        assert not rejected.ok and rejected.json()["code"] == "INVALID_CREDENTIALS"
        print("The changed password and test PDF survived a stop and start.", flush=True)
    browser.close()
