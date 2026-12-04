"""Send and receive through a fixture mailbox using the normal plMail interface."""
import imaplib
import os
import re
import smtplib
import ssl
import sys
import time
from email.message import EmailMessage
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ['PLMAIL_TEST_STATE'])
origin = os.environ['PLMAIL_ORIGIN']
account = 'reader@plmail.test'
mail_host = 'mail.plmail.test'
incoming = 'Incoming Umbrel mail check'
outgoing = 'Outgoing Umbrel mail check'
tls = ssl.create_default_context(cafile=str(state / 'mail-ca.crt'))
phase = sys.argv[1]


def deliver_fixture_message():
    message = EmailMessage()
    message['From'] = 'sender@plmail.test'
    message['To'] = account
    message['Subject'] = incoming
    message.set_content('A message delivered by the fixture and read in plMail.')
    port = int((state / 'smtp-port').read_text())
    for attempt in range(30):
        try:
            with smtplib.SMTP_SSL('127.0.0.1', port, context=tls, timeout=5) as smtp:
                smtp.login(account, 'fixture-pass')
                smtp.send_message(message)
            return
        except (ConnectionError, smtplib.SMTPServerDisconnected):
            if attempt == 29:
                raise
            time.sleep(2)


def verify_delivery():
    port = int((state / 'imap-port').read_text())
    with imaplib.IMAP4_SSL('127.0.0.1', port, ssl_context=tls, timeout=8) as imap:
        imap.login(account, 'fixture-pass')
        for _ in range(45):
            imap.select('INBOX', readonly=True)
            status, ids = imap.search(None, 'SUBJECT', f'"{outgoing}"')
            if status == 'OK' and ids[0]:
                return
            time.sleep(2)
    raise AssertionError('The fixture mailbox never received the message composed in plMail.')


if phase == 'send':
    deliver_fixture_message()

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    # The host script separately verifies this gateway's certificate using Umbrel's CA.
    page = browser.new_page(base_url=origin, ignore_https_errors=True, locale='en-US', viewport={'width': 1440, 'height': 960})
    page.set_default_timeout(25000)
    page.goto('/login')
    page.locator('#inputEmail').fill('admin@plmail.local')
    page.locator('#password').fill((state / 'login-password').read_text().strip())
    page.get_by_role('button', name='Sign in').click()
    expect(page).to_have_url(re.compile(r'/mail/inbox'), timeout=45000)
    if phase == 'send':
        page.locator('#onboarding-skip-all').click()
        expect(page.locator('#onboarding-done')).to_be_visible()
        page.goto('/settings/accounts')
        section = page.locator('section').filter(has=page.locator('#settings-account-list'))
        section.get_by_role('button', name='Add account').click()
        for name, value in {'email': account, 'username': account, 'password': 'fixture-pass', 'imapHost': mail_host,
                            'imapPort': '3993', 'smtpHost': mail_host, 'smtpPort': '3465'}.items():
            page.locator(f'input[name="account[{name}]"]').fill(value)
        for name in ['imapEncryption', 'smtpEncryption']:
            page.locator(f'select[name="account[{name}]"]').select_option('ssl')
        page.locator('#modal button[type="submit"]').click()
        expect(page.locator('#settings-account-list')).to_contain_text(account)
    page.goto('/mail/inbox')
    # Both background sync and initial indexing can finish after the inbox first opens.
    for _ in range(45):
        if page.get_by_text(incoming, exact=True).first.is_visible():
            break
        page.wait_for_timeout(2000)
        page.reload(wait_until='domcontentloaded')
    expect(page.get_by_text(incoming, exact=True).first).to_be_visible()
    if phase == 'send':
        page.get_by_role('link', name='Compose', exact=True).click()
        dock = page.locator('#compose_dock')
        recipient = dock.locator('.ts-control input').first
        recipient.fill(account)
        recipient.press('Enter')
        dock.locator('input[name="compose[subject]"]').fill(outgoing)
        dock.locator('[data-compose--compose-toolbar-target="editor"]').fill('Sent by plMail using the configured SMTP account.')
        dock.get_by_role('button', name=re.compile(r'^Send')).first.click()
        verify_delivery()
    else:
        page.goto('/settings/accounts')
        expect(page.locator('#settings-account-list')).to_contain_text(account)
    browser.close()
