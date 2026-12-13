"""Exercise Open Archiver through the real Umbrel HTTPS proxy with a synthetic mailbox."""
import io
import sys
import time
import zipfile
from email.message import EmailMessage
from email.policy import SMTP

from playwright.sync_api import sync_playwright

dashboard = f"https://{sys.argv[1]}"
origin = dashboard + ":8990"
install = sys.argv[2] == "install"
owner = "owner@example.test"
password = "Disposable-Archive-Test-2026!"
subject = "Receipt for the reading room"


def fixture():
    mail = EmailMessage(policy=SMTP)
    mail["Subject"] = subject
    mail["From"] = "sender@example.test"
    mail["To"] = owner
    mail["Date"] = "Mon, 04 May 2026 10:00:00 +0000"
    mail["Message-ID"] = "<receipt-154@example.test>"
    mail.set_content("The reading room has new bookshelves.")
    mail.add_attachment("Inventory code birchwoodcatalogue", filename="receipt.txt")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("Inbox/receipt.eml", mail.as_bytes())
    return {"name": "mail.zip", "mimeType": "application/zip", "buffer": output.getvalue()}


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ("/", "/setup", "/api/v1/auth/status"):
        assert api.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403), path
    assert api.post(dashboard + "/trpc/user.login",
                    data={"password": "disposable-openarchiver-host"},
                    headers={"Origin": dashboard}).ok
    page = context.new_page()
    page.set_default_timeout(45000)
    page.goto("/")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.wait_for_url(origin + ("/setup" if install else "/signin"))
    if install:
        page.locator("#first_name").fill("Test")
        page.locator("#last_name").fill("Owner")
    page.locator("#email").fill(owner)
    page.locator("#password").fill(password)
    with page.expect_response(origin + "/api/v1/auth/" + ("setup" if install else "login")) as auth:
        page.locator("form button[type=submit]").click()
    assert auth.value.ok, auth.value.status
    token = auth.value.json()["accessToken"]
    page.wait_for_url(origin + "/dashboard")
    headers = {"Authorization": f"Bearer {token}", "Origin": origin}
    assert api.get("/api/v1/auth/status").json()["needsSetup"] is False
    print("Signed in through Umbrel on", sys.argv[2], flush=True)

    if install:
        upload = api.post("/api/v1/upload", multipart={"file": fixture()}, headers=headers)
        assert upload.ok, upload.status
        source = api.post("/api/v1/ingestion-sources", headers=headers, data={
            "name": "Test mailbox", "provider": "eml_import",
            "providerConfig": {"type": "eml_import", "uploadedFileName": "mail.zip",
                               "uploadedFilePath": upload.json()["filePath"]},
        })
        assert source.status == 201, source.status
        print("Created the disposable EML source", flush=True)

    for attempt in range(55):
        result = api.get("/api/v1/search?keywords=birchwoodcatalogue&searchIn=attachment_content",
                         headers=headers)
        if result.ok and result.json()["hits"]:
            break
        time.sleep(3)
    else:
        raise AssertionError(f"Attachment search did not return the message (HTTP {result.status})")
    hit, = result.json()["hits"]
    assert hit["subject"] == subject and hit["hasAttachments"]
    message = api.get("/api/v1/archived-emails/" + hit["id"], headers=headers)
    assert message.ok, message.status
    assert b"bookshelves" in bytes(message.json()["raw"]["data"])
    print("Attachment search and decrypted message verified", flush=True)
    browser.close()
