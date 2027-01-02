"""Exercise a new installation over trusted LAN HTTPS with synthetic documents."""
import hashlib
import re
import subprocess
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

domain, phase, directory = sys.argv[1:]
owner, password = sys.stdin.read().splitlines()
dashboard = f"https://{domain}"
origin = f"{dashboard}:18899"
fixture = Path(directory)
email = "mira@example.com"
profile = dict(name="Mira Ellis", email=email, phone="2025550145",
               company="Tide Studio", jobTitle="Designer", timezone="Europe/Berlin")


def parse(path, data=None, session=None):
    headers = {"X-Parse-Application-Id": "opensign"}
    if session:
        headers["X-Parse-Session-Token"] = session
    reply = api.fetch("/api/app/" + path, method="POST" if data is not None else "GET",
                      headers=headers, data=data)
    assert reply.ok, (path.split('/')[0], reply.status)
    return reply.json()


def valid_pdf(label, file_url):
    assert file_url.startswith(origin + "/api/app/files/opensign/")
    bare = file_url.split("?")[0]
    assert api.get(bare).status == 400
    reply = api.get(file_url)
    assert reply.ok and reply.body().startswith(b"%PDF-")
    target = fixture / (label + ".pdf")
    if phase == "install":
        target.write_bytes(reply.body())
    else:
        assert target.read_bytes() == reply.body()
    if label != "URL":
        result = subprocess.run(["pdfsig", "-nocert", str(target)], check=True,
                                capture_output=True, text=True).stdout
        assert "OpenSign on Umbrel" in result and "Signature is Valid" in result, label
    return hashlib.sha256(reply.body()).hexdigest()


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1200, "height": 900})
    api = context.request
    for route in ["/", "/api/app/health", "/api/app/users/me", "/pdf.worker.min.mjs"]:
        assert api.get(route, max_redirects=0).status == 302, route
    assert api.post(dashboard + "/trpc/user.login", data={"password": owner},
                    headers={"Origin": dashboard}).ok
    assert api.get("/api/app/health").json()["status"] == "ok"
    assert api.get("/version.txt").text().strip() == "v3.3.4"
    assert len(api.get("/pdf.worker.min.mjs").body()) > 900000
    assert len(api.get("/api/public/times.ttf").body()) > 300000
    if phase == "install":
        assert parse("functions/getlogobydomain", {"domain": domain})["result"]["user"] == "not_exist"
        user = parse("users", dict(email=email, username=email, password=password,
                                   name=profile["name"], phone=profile["phone"]))
        assert parse("functions/addadmin", {"userDetails": profile}, user["sessionToken"])["result"]["sessionToken"]
    token = parse("login", {"username": email, "password": password})["sessionToken"]
    assert parse("functions/getUserDetails", {}, token)["result"]["UserRole"] == "contracts_Admin"
    print("Protected HTTPS, local assets and administrator login verified")

    # The PDF renderer must not need any third-party JavaScript or fonts.
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/", wait_until="domcontentloaded")
    page.locator("#email").fill(email)
    page.locator("#password").fill(password)
    page.get_by_role("button", name="Log in", exact=True).click()
    page.wait_for_url("**/dashboard/**")
    assert page.evaluate("window.isSecureContext && location.origin") == origin

    if phase == "install":
        blank = context.new_page()
        blank.set_content("<h1>Print approval</h1><p>Tide Studio / Spring edition</p>")
        pdf = blank.pdf()
        blank.close()
        page.goto("/form/sHAnZphf69", wait_until="domcontentloaded")
        page.locator("input[type=file]").first.set_input_files(dict(
            name="Proof.pdf", mimeType="application/pdf", buffer=pdf))
        title = page.locator("input[name=Name]")
        expect(title).to_have_value(re.compile(r".+"), timeout=30000)
        title.fill("Print approval")
        page.locator("input[name=Note]").fill("First print run")
        page.get_by_role("button", name="Next", exact=True).click()
        page.wait_for_url("**/signaturePdf/*")
        doc = page.url.rsplit("/", 1)[-1]
        assert re.fullmatch(r"[a-zA-Z0-9]+", doc)
        (fixture / "document").write_text(doc)
        page.locator("canvas").nth(1).wait_for(state="visible")
        page.wait_for_function("document.querySelectorAll('canvas')[1]?.width > 200")
        print("PDF uploaded and rendered in the browser")
        tour = page.locator("button.reactour__close-button")
        tour.wait_for(state="visible", timeout=20000)
        tour.click()
        page.locator('.os-widget-button[aria-label="signature"]').click()
        widget = page.locator(".react-draggable").first
        widget.wait_for()
        if not page.get_by_text("Type", exact=True).is_visible():
            widget.dblclick()
        page.get_by_text("Type", exact=True).click()
        page.get_by_placeholder("Your signature").fill("Mira Ellis")
        page.get_by_role("button", name="Save", exact=True).click()
        widget.locator('img[alt="signature"]').wait_for()
        page.get_by_role("button", name="Finish", exact=True).click()
        page.get_by_text("Successfully signed!", exact=True).wait_for()
        print("Document signed through the editor")
    else:
        doc = (fixture / "document").read_text()
        page.goto("/signaturePdf/" + doc, wait_until="domcontentloaded")
        page.get_by_text("Certificate", exact=True).first.wait_for()
        page.locator("canvas").nth(1).wait_for(state="visible")
    for attempt in range(35):
        record = parse("classes/contracts_Document/" + doc, session=token)
        if record.get("CertificateUrl"):
            break
        time.sleep(1)
    assert record["IsCompleted"] and record["Name"] == "Print approval"
    assert any(entry["Activity"] == "Signed" for entry in record["AuditTrail"])
    valid_pdf("URL", record["URL"])
    assert valid_pdf("SignedUrl", record["SignedUrl"]) == record["DocumentHash"]
    valid_pdf("CertificateUrl", record["CertificateUrl"])
    print("Original, signed PDF, audit trail and completion certificate verified", phase)
    browser.close()
