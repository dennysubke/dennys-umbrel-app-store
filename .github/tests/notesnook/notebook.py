import json
import os
import re
import secrets
import ssl
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPSHandler, ProxyHandler

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ['RUNNER_TEMP']) / 'notesnook'
origin = (state / 'origin').read_text().strip()
creating = sys.argv[1] == 'write'
attachment = b'Notesnook attachment round trip on Umbrel'
name = 'UmbrElAttachment01'
title = 'Field notes from the coast'


def receive_mail(subject):
    wget = ['docker', 'exec', 'notesnook-host', 'docker', 'exec', 'denny-notesnook_web_1', 'wget', '-qO-']
    base = 'http://notesnook-test-mail:8025/api/v1/'
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        inbox = json.loads(subprocess.check_output(wget + [base + 'messages']))
        for item in inbox['messages']:
            if subject in item['Subject'].lower():
                return json.loads(subprocess.check_output(wget + [base + 'message/' + item['ID']]))['Text']
        time.sleep(0.5)
    raise AssertionError('Expected email did not arrive: ' + subject)

with sync_playwright() as pw:
    api = pw.request.new_context()
    config = api.get(origin + '/config.js').text()
    urls = dict(re.findall(r'(NN_\w+):"(https://[^"\s]+)"', config))
    assert urls['NN_API_HOST'] == origin + '/sync'
    assert urls['NN_AUTH_HOST'] == origin + '/auth'
    assert urls['NN_SSE_HOST'] == origin + '/events'
    publish = urls['NN_MONOGRAPH_HOST']
    assert urlsplit(publish).hostname != urlsplit(origin).hostname
    setup = api.get(origin + '/umbrel-servers.txt').text()
    assert all(url in setup for url in urls.values())
    trusted = build_opener(ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context(cafile=str(state / 'ca.crt'))))
    for key, path, identity in [('NN_API_HOST','/version','notesnook-sync'), ('NN_AUTH_HOST','/version','auth'), ('NN_SSE_HOST','/version','sse'), ('NN_MONOGRAPH_HOST','/api/version','monograph')]:
        with trusted.open(urls[key] + path, timeout=15) as response:
            info = json.load(response)
        assert (info['id'], info['instance']) == (identity, 'Notesnook on Umbrel'), info
    assert api.get(origin + '/sync/users').status == 401
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.on('requestfailed', lambda req: print('Request failed:', urlsplit(req.url).path, req.failure, flush=True))
    page.goto(origin)
    expect(page.get_by_text('Using Notesnook on Umbrel', exact=False)).to_be_visible(timeout=60000)
    if creating:
        # Register through the real web client and capture its issued access token to
        # exercise the routes used by native clients with the very same account.
        email = 'test-' + secrets.token_hex(5) + '@example.com'
        password = secrets.token_urlsafe(24)
        page.locator('input[type=email]').fill(email)
        passwords = page.locator('input[type=password]')
        passwords.nth(0).fill(password)
        passwords.nth(1).fill(password)
        with page.expect_response(lambda r: r.url == origin + '/sync/users' and r.request.method == 'POST', timeout=90000) as signup:
            page.get_by_role('button', name='Create account', exact=True).click()
        assert signup.value.ok, (signup.value.status, signup.value.text()[:300])
        token = signup.value.json()['access_token']
        (state / 'token').write_text(token)
        (state / 'login').write_text(json.dumps([email, password]))
    else:
        token = (state / 'token').read_text()
        email, password = json.loads((state / 'login').read_text())
        page.get_by_role('button', name='Login', exact=True).click()
        page.locator('input[type=email]').fill(email)
        page.locator('button[type=submit]').click()
        code_field = page.locator('input[autocomplete=one-time-code]')
        code_field.wait_for()
        code = re.search(r'\b\d{6}\b', receive_mail('2fa code'))[0]
        code_field.fill(code)
        page.locator('button[type=submit]').click()
        page.locator('input[type=password]').fill(password)
        page.locator('button[type=submit]').click()

    new_note = page.locator('button[title="Add a note"]').first
    new_note.wait_for(timeout=90000)
    private_title = 'Private coastal observations'
    private_body = 'The saltmarsh path was clear at low tide.'
    if creating:
        new_note.click()
        page.locator('textarea.editorTitle:visible').last.fill(private_title)
        page.locator('.ProseMirror:visible').last.fill(private_body)
        expect(page.get_by_text(private_body, exact=True).first).to_be_visible()
        expect(page.get_by_text(private_title, exact=True).first).to_be_visible(timeout=30000)
        page.locator('button[title^="Synced " i], button[title="click to sync" i]').first.click(timeout=45000)
        expect(page.locator('button[title^="Synced " i], button[title="click to sync" i]').first).to_be_visible(timeout=45000)
    else:
        card = page.get_by_text(private_title, exact=True).first
        card.click(timeout=90000)
        expect(page.locator('.ProseMirror:visible').last).to_contain_text(private_body)

    headers = {'Authorization': 'Bearer ' + token}
    response = api.get(origin + '/sync/users', headers=headers)
    assert response.ok, response.status
    if creating:
        response = api.put(origin + '/sync/s3', params={'name': name}, data=attachment, headers=headers)
        assert response.ok, response.status
        content = json.dumps({'type': 'html', 'data': '<p>High water at noon.</p>'})
        response = api.post(origin + '/sync/monographs/v2', data={'id': secrets.token_hex(12), 'title': title, 'content': content}, headers=headers)
        assert response.ok, response.status
        shared = response.json()['publishUrl']
        assert shared.startswith(publish + '/s/')
        (state / 'shared').write_text(shared)
    signed = api.get(origin + '/sync/s3', params={'name': name}, headers=headers)
    assert signed.ok, signed.status
    link = signed.text().strip('"')
    assert link.startswith(origin + '/attachments/')
    download = api.get(link)
    assert download.ok and download.body() == attachment, download.status
    page.goto(origin + '/umbrel-servers.txt')
    expect(page.locator('body')).to_contain_text(urls['NN_AUTH_HOST'])
    page.goto((state / 'shared').read_text())
    expect(page.get_by_text('High water at noon.', exact=False).first).to_be_visible(timeout=30000)
    if not creating:
        refused = api.post(origin + '/sync/users', form={'email': 'new@example.com', 'password': secrets.token_urlsafe(24), 'client_id': 'notesnook'})
        assert not refused.ok and 'not allowed' in refused.text().lower()
        recovery = api.post(origin + '/auth/account/recover', form={'email': email, 'client_id': 'notesnook'})
        assert recovery.ok, recovery.status
        link = re.search(r'https://[^\s]+/_account/confirm\?[^\s]+', receive_mail('reset'))[0]
        assert link.startswith(origin + '/_account/confirm?')
        confirmed = api.get(link, max_redirects=0)
        assert confirmed.status == 302 and confirmed.headers['location'].startswith(origin + '/account/recovery?')
    browser.close()
