"""Exercise the Monline setup, subscription list and backup through the installed app."""
import io
import json
import os
import secrets
import sys
import tarfile
from pathlib import Path

from playwright.sync_api import sync_playwright

state = Path(os.environ['RUNNER_TEMP']) / 'monline'
origin = (state / 'origin').read_text().strip()
creating = sys.argv[1] == 'write'
password_file = state / 'password'
if creating:
    password_file.write_text(secrets.token_hex(18))
password = password_file.read_text()
email = 'reader@example.test'
subscription = 'Umbrel book club'

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(ignore_https_errors=True, locale='en-US')
    page.set_default_timeout(40000)
    page.goto(origin)
    assert page.evaluate('window.isSecureContext && !!crypto.subtle')
    assert page.request.get(origin + '/api/subscriptions/export').status == 403
    if creating:
        page.get_by_role('button', name='Start a new installation').click()
        for field, value in {'username': 'Umbrel Reader', 'email': email, 'password': password, 'passwordConfirm': password}.items():
            page.locator('#setup-' + field).fill(value)
        next_step = page.get_by_role('button', name='Next', exact=True)
        next_step.click()
        assert page.locator('#setup-serverUrl').input_value() == origin
        page.locator('#setup-budget').fill('120')
        next_step.click()
        next_step.click()
        page.get_by_role('button', name='Finish setup').click()
    else:
        page.locator('#email').fill(email)
        page.locator('#password').fill(password)
        page.locator('form button[type=submit]').click()
    page.wait_for_url('**/dashboard')
    cookie = next(c for c in page.context.cookies() if c['name'] == 'monline_session')
    assert cookie['secure'] and cookie['httpOnly']
    page.goto(origin + '/subscriptions')
    if creating:
        page.get_by_role('button', name='Add subscription', exact=True).first.click()
        dialog = page.get_by_role('dialog')
        dialog.locator('#subscription-name').fill(subscription)
        dialog.locator('#subscription-price').fill('12.50')
        dialog.locator('#subscription-category').click()
        page.get_by_role('option', name='Education', exact=True).click()
        dialog.get_by_role('button', name='Save', exact=True).click()
        dialog.wait_for(state='hidden')
    page.get_by_text(subscription, exact=True).first.wait_for()
    if not creating:
        refresh = page.request.post(origin + '/api/auth/refresh', headers={'Origin': origin})
        assert refresh.ok, f'Session refresh returned HTTP {refresh.status}'
        session = refresh.json()
        headers = {'Authorization': 'Bearer ' + session['token']}
        records = page.request.get(origin + '/api/data/subscriptions', headers=headers).json()['items']
        assert any(row['name'] == subscription and row['price'] == 12.5 for row in records)
        backup = page.request.post(origin + '/api/db/backup', headers=headers, data={'password': password})
        assert backup.ok, f'Instance backup returned HTTP {backup.status}'
        with tarfile.open(fileobj=io.BytesIO(backup.body()), mode='r:gz') as archive:
            assert json.load(archive.extractfile('manifest.json'))['appVersion']
            assert archive.extractfile('monline.db').read(16) == b'SQLite format 3\x00'
    browser.close()
