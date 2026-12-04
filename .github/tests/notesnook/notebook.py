import json
import os
import re
import secrets
import ssl
import sys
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
with sync_playwright() as pw:
    api = pw.request.new_context(ignore_https_errors=True)
    config = api.get(origin + '/config.js').text()
    urls = dict(re.findall(r'(NN_\w+):"(https://[^"\s]+)"', config))
    assert urls['NN_API_HOST'] == origin + '/sync'
    assert urls['NN_AUTH_HOST'] == origin + '/auth'
    assert urls['NN_SSE_HOST'] == origin + '/events'
    publish = urls['NN_MONOGRAPH_HOST']
    assert urlsplit(publish).hostname != urlsplit(origin).hostname
    trusted = build_opener(ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context(cafile=str(state / 'ca.crt'))))
    for key, path, identity in [('NN_API_HOST','/version','notesnook-sync'), ('NN_AUTH_HOST','/version','auth'), ('NN_SSE_HOST','/version','sse'), ('NN_MONOGRAPH_HOST','/api/version','monograph')]:
        with trusted.open(urls[key] + path, timeout=15) as response:
            info = json.load(response)
        assert (info['id'], info['instance']) == (identity, 'Notesnook on Umbrel'), info
    assert api.get(origin + '/sync/users').status == 401
    browser = pw.chromium.launch()
    page = browser.new_page(ignore_https_errors=True)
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
    else:
        token = (state / 'token').read_text()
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
    page.goto((state / 'shared').read_text())
    expect(page.get_by_text('High water at noon.', exact=False).first).to_be_visible(timeout=30000)
    browser.close()
