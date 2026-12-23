"""Exercise the private SMTP receiver and Umbrel's authenticated HTTPS gateway."""
import smtplib
import sys
from email.message import EmailMessage

from playwright.sync_api import expect, sync_playwright

domain, lan_ip, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":8025"
owner = sys.stdin.readline().strip()
subject = "Confirm your test account"
attachment = b"Example attachment\n"
expect.set_options(timeout=30000)


def submit_mail():
    message = EmailMessage()
    message["From"] = "Example Shop <shop@example.test>"
    message["To"] = "alex+signup@example.test"
    message["Subject"] = subject
    message.set_content("Welcome in plain text")
    message.add_alternative("<p>Welcome in <b>HTML</b></p>", subtype="html")
    message.add_attachment(attachment, maintype="text", subtype="plain", filename="details.txt")
    with smtplib.SMTP(lan_ip, 1025, timeout=15) as smtp:
        assert smtp.ehlo()[0] == 250
        assert not smtp.has_extn("auth") and not smtp.has_extn("starttls")
        assert int(smtp.esmtp_features["size"]) == 10 * 1024 * 1024
        assert not smtp.send_message(message)


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1440, "height": 940})
    api = context.request
    for path in ("/", "/api/v1/messages", "/api/v1/info", "/api/events"):
        response = api.get(path, max_redirects=0)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    # A guest may receive a login redirect from Umbrel before Mailpit sees
    # the request. Submit a valid payload and verify the inbox count below.
    blocked = api.post("/api/v1/send", data={
        "From": {"Email": "guest@example.test"},
        "To": [{"Email": "recipient@example.test"}],
        "Subject": "Guest mail must never arrive",
        "Text": "Denied by the Umbrel gateway",
    }, headers={"Origin": origin}, max_redirects=0)
    print(phase, "Unauthenticated API submission returned", blocked.status)
    assert blocked.status in (401, 403) or (
        blocked.status in (301, 302, 303, 307, 308) and "/app-auth" in blocked.headers["location"]
    )
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(30000)
    errors = []
    page.on("pageerror", lambda error: errors.append(error.name))
    page.goto("/", wait_until="domcontentloaded")
    if "/app-auth" in page.url:
        page.locator('input[type="password"]').fill(owner)
        page.get_by_role("button", name="Open Mailpit").click()

    rows = page.get_by_test_id("message-subject")
    if phase == "install":
        expect(page.get_by_text("No messages in your mailbox")).to_be_visible()
        submit_mail()
    expect(rows).to_have_text([subject])
    info = api.get("/api/v1/info").json()
    assert info["Messages"] == 1 and info["LatestVersion"] == "disabled"
    assert not api.get("/api/v1/webui").json()["MessageRelay"]["Enabled"]
    summary = api.get("/api/v1/messages").json()["messages"][0]
    assert "signup" in summary["Tags"] and summary["Attachments"] == 1
    if phase == "restart":
        assert summary["Read"]
    print(phase, "SMTP capture, tags and protected API verified")

    search = page.get_by_label("Search mailbox")
    search.fill("tag:signup")
    search.press("Enter")
    page.wait_for_url("**/search?*")
    expect(rows).to_have_text([subject])
    rows.first.click()
    expect(page.frame_locator("#preview-html").locator("p")).to_have_text("Welcome in HTML")
    card = page.locator("#nav-html").get_by_test_id("attachment-card").filter(has_text="details.txt")
    expect(card).to_be_visible()
    assert api.get(card.get_attribute("href")).body() == attachment
    page.locator("#nav-plain-text-tab:visible").click()
    expect(page.locator("#nav-plain-text")).to_contain_text("Welcome in plain text")
    page.locator("#nav-headers-tab:visible").click()
    expect(page.locator("#nav-headers")).to_contain_text("shop@example.test")
    page.locator("#nav-html-check-tab:visible").click()
    expect(page.locator("#nav-html-check")).to_be_visible()
    assert not errors, errors
    print(phase, "Search, HTML, text, headers and attachment download verified")
    browser.close()
