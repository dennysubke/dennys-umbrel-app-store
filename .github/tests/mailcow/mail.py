"""Exercise the browser, authenticated mail submission and persisted IMAP mailbox."""
import email.message
import imaplib
import json
import os
import re
from pathlib import Path
import secrets
import smtplib
import ssl
import subprocess
import sys
import time
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

mode = sys.argv[1]
domain = "umbrel-ci.example.org"
address = f"reader@{domain}"
marker = "Umbrel mailcow delivery test"
# The disposable fixture has its own new private certificate.
tls = ssl._create_unverified_context()
app_id = "denny-mailcow"
secret_file = Path(os.environ["RUNNER_TEMP"]) / "mailcow-ci-mailbox"
if mode == "create":
    mailbox_password = secrets.token_urlsafe(24) + "aA1!"
    secret_file.touch(mode=0o600)
    secret_file.write_text(mailbox_password)
else:
    mailbox_password = secret_file.read_text()

app = json.loads(subprocess.check_output(
    ["docker", "exec", "mailcow-host", "umbreld", "client", "apps.list.query"]
))
credentials = next(row["credentials"] for row in app if row["id"] == app_id)
origin = "https://umbrel.local:12480"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(ignore_https_errors=True)
    page.goto(origin + "/admin/", wait_until="domcontentloaded")
    page.locator("#login_user").fill(credentials["defaultUsername"])
    page.locator("#pass_user").fill(credentials["defaultPassword"])
    page.locator("#pass_user").press("Enter")
    page.wait_for_url("**/admin/dashboard", timeout=85000)
    if mode == "create":
        def add(kind, fields):
            # The UI reloads after each write because mailcow rotates its CSRF token.
            page.reload(wait_until="load")
            reply = page.evaluate("""async ([kind, fields]) => {
                const response = await fetch('/api/v1/add/' + kind, {
                    method: 'POST',
                    headers: {'X-Requested-With': 'XMLHttpRequest'},
                    body: new URLSearchParams({attr: JSON.stringify(fields), csrf_token})
                });
                return response.json();
            }""", [kind, fields])
            rows = reply if isinstance(reply, list) else [reply]
            assert any(row.get("type") == "success" for row in rows), (kind, [row.get("msg") for row in rows])

        add("domain", {"domain": domain, "description": "Disposable CI domain", "aliases": 4,
                       "mailboxes": 2, "defquota": 32, "maxquota": 64, "quota": 128,
                       "restart_sogo": 1, "active": 1})
        add("mailbox", {"domain": domain, "local_part": "reader", "name": "Test Reader",
                        "password": mailbox_password, "password2": mailbox_password,
                        "quota": 32, "active": 1, "force_pw_update": 0})
    browser.close()

def retry(test, seconds=240):
    deadline = time.monotonic() + seconds
    while True:
        try:
            return test()
        except (AssertionError, OSError, imaplib.IMAP4.error, smtplib.SMTPException):
            if time.monotonic() > deadline:
                raise
            time.sleep(4)

if mode == "create":
    message = email.message.EmailMessage()
    message["From"] = message["To"] = address
    message["Subject"] = marker
    message.set_content("This fixture message stays in the test mailbox.")

    def deliver():
        with smtplib.SMTP("127.0.0.1", 12587, timeout=15) as smtp:
            smtp.starttls(context=tls)
            smtp.login(address, mailbox_password)
            assert not smtp.send_message(message)

    retry(deliver)

def retrieve():
    with imaplib.IMAP4_SSL("127.0.0.1", 12993, ssl_context=tls, timeout=15) as inbox:
        inbox.login(address, mailbox_password)
        assert inbox.select("INBOX", readonly=True)[0] == "OK"
        status, ids = inbox.search(None, "SUBJECT", f'"{marker}"')
        assert status == "OK" and ids[0]

retry(retrieve)
print("Admin login and IMAP delivery verified", mode, flush=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(ignore_https_errors=True)
    def trace_document(response):
        if response.request.is_navigation_request():
            target = urlsplit(response.url)
            print("Webmail navigation", response.status, target.scheme, target.netloc, target.path, flush=True)

    def trace_failure(request):
        if request.is_navigation_request():
            print("Webmail navigation failed", urlsplit(request.url).path, request.failure, flush=True)

    def sogo_ready():
        # New domains take effect when the groupware workers have restarted.
        response = page.request.get(origin + "/SOGo/so/", max_redirects=0)
        assert response.status in (200, 301, 302, 303), response.status

    retry(sogo_ready)
    page.on("response", trace_document)
    page.on("requestfailed", trace_failure)
    page.goto(origin + "/", wait_until="domcontentloaded")
    page.locator("#login_user").fill(address)
    page.locator("#pass_user").fill(mailbox_password)
    page.locator("#pass_user").press("Enter")
    page.wait_for_url(re.compile(r"/SOGo/so/.+/Mail/view"), wait_until="domcontentloaded", timeout=90000)
    page.get_by_text(marker, exact=True).first.wait_for(timeout=90000)
    browser.close()
print("Delivered message visible in SOGo webmail", mode)
