import os
import re
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/', wait_until='domcontentloaded')
    key = fixture / '.local-test'
    email = 'alex@example.invalid'
    if phase == 'install':
        with os.fdopen(os.open(key, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as stream:
            stream.write(secrets.token_urlsafe(27))
        page.wait_for_url('**/first-setup')
        page.fill('#username', 'Alex')
        page.fill('#email', email)
        page.fill('#ca_name', 'Studio Root')
        page.fill('#password', key.read_text())
        page.click('button[type=submit]')
    page.wait_for_url('**/login')
    page.fill('#email', email)
    page.fill('#password', key.read_text())
    page.click('button[type=submit]')
    page.wait_for_url(re.compile('/overview$', re.I))
    certs = page.locator('.active-certs')
    if phase == 'install':
        for name in ['Field Tablet', 'Editing Suite', 'Office Laptop']:
            page.get_by_role('button', name='Create New Certificate').click()
            page.fill('#certName', name)
            page.select_option('#userId', '1')
            page.get_by_role('button', name='Create Certificate', exact=True).click()
            expect(certs).to_contain_text(name, timeout=30000)
    expect(certs).to_contain_text('Office Laptop')
