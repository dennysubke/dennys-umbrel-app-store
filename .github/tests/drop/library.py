import datetime
import json
import os
import secrets
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import jwt
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from playwright.sync_api import sync_playwright

ORIGIN = os.environ['DROP_ORIGIN']
STATE = Path(os.environ['DROP_TEST_STATE'])
GAME = 'Star Orchard'
PAYLOAD = b'#!/bin/sh\nexit\n'


def api(client, path, *, data=None, headers=None):
    response = client.fetch('/api/v1/' + path, method='GET' if data is None else 'POST',
                            data=data, headers=headers)
    if not response.ok:
        message = response.json().get('statusMessage') if 'application/json' in response.headers.get('content-type', '') else ''
        raise AssertionError(f'{path.split("?")[0]} returned {response.status} {message}')
    body = response.text()
    if not body:
        return None
    if 'application/json' in response.headers.get('content-type', ''):
        return response.json()
    return body


def wait_for(fetch, label):
    for _ in range(90):
        value = fetch()
        if value:
            return value
        time.sleep(1)
    raise AssertionError(f'Timed out waiting for {label}')


def setup(page, credentials):
    url = (STATE / 'setup-url').read_text().strip()
    parsed = urlsplit(url)
    assert parsed.scheme + '://' + parsed.netloc == ORIGIN and parsed.path == '/setup'
    setup_headers = {'Authorization': 'Bearer ' + parse_qs(parsed.query)['token'][0]}
    page.goto(url)
    page.get_by_role('button', name='Setup your admin account.').wait_for()
    api_client = page.context.request
    source = api(api_client, 'admin/library/sources', headers=setup_headers,
                 data={'name': 'Games', 'backend': 'Filesystem', 'options': {'baseDir': '/library'}})
    assert source['working']
    expiry = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)
    invite = api(api_client, 'admin/auth/invitation', headers=setup_headers,
                 data={'isAdmin': True, 'expires': expiry.isoformat()})
    assert invite['inviteUrl'].startswith(ORIGIN + '/auth/register?id=')
    user = api(api_client, 'auth/signup/simple', data={**credentials, 'email': 'player@example.invalid',
                                                       'invitation': invite['id']})
    assert user['admin'] and user['username'] == credentials['username']
    api(api_client, 'setup', data={}, headers=setup_headers)
    (STATE / 'setup-url').unlink()


def sign_in(page, credentials):
    page.goto(ORIGIN + '/auth/signin')
    # Nuxt serves the form before Vue attaches its submit handler.
    page.wait_for_function("() => document.querySelector('#__nuxt')?.__vue_app__?.config.globalProperties.$nuxt?.isHydrating === false")
    page.locator('#username').fill(credentials['username'])
    page.locator('#password').fill(credentials['password'])
    with page.expect_response(lambda r: urlsplit(r.url).path == '/api/v1/auth/signin/simple' and r.request.method == 'POST') as signin:
        page.get_by_role('button', name='Sign in', exact=True).click()
    response = signin.value
    submitted = response.request.post_data_json
    assert all(submitted.get(k) == v for k, v in credentials.items()), 'The form submitted different credentials'
    result = response.json()
    assert response.ok and result.get('result') == 'signin', (response.status, result.get('message'), result.get('statusMessage'))
    assert api(page.context.request, 'admin') is True


def import_game(client):
    available = api(client, 'admin/import/game')['unimportedGames']
    source = next(item['library'] for item in available if item['game'] == GAME)
    api(client, 'admin/import/game', data={'library': source['id'], 'path': GAME, 'type': 'Game'})
    games = wait_for(lambda: api(client, 'admin/library')['results'], 'game import')
    game = next(row['game'] for row in games if row['game']['libraryPath'] == GAME)
    version = next(v for v in api(client, 'admin/import/version?id=' + game['id'])['versions'] if v['name'] == '1.0')
    api(client, 'admin/import/version', data={'id': game['id'], 'version': version, 'displayName': '1.0',
        'launches': [{'platform': 'Linux', 'name': 'Play', 'launch': 'play.sh'}], 'setups': []})
    versions = wait_for(lambda: api(client, f"admin/game/{game['id']}/versions"), 'version import')
    return game['id'], versions[0]['versionId']


def pair_client(session, device):
    location = api(device, 'client/auth/initiate', data={'name': 'Umbrel CI desktop', 'platform': 'linux',
                                                          'capabilities': {}, 'mode': 'callback'})
    client_id = location.rsplit('/', 1)[1]
    api(session, 'client/auth?id=' + client_id)
    callback = api(session, 'client/auth/callback', data={'id': client_id})
    token = callback['token'].split('/', 1)[1]
    return api(device, 'client/auth/handshake', data={'clientId': client_id, 'token': token})


def download(client, paired, game_id, version_id):
    now = int(time.time())
    signed = jwt.encode({'nbf': now, 'exp': now + 30}, paired['private'], algorithm='ES384')
    auth = {'Authorization': f"JWT {paired['id']} {signed}"}
    depots = api(client, 'client/depots', headers=auth)
    depot = next(x['endpoint'] for x in depots if x['endpoint'] == ORIGIN + '/api/v1/depot/')
    details = api(client, 'client/game/manifest?version=' + version_id, headers=auth)
    manifest = details['manifests'][version_id]
    chunk_id, chunk = next(iter(manifest['chunks'].items()))
    response = client.get(f'{depot}content/{game_id}/{version_id}/{chunk_id}')
    assert response.ok and details['downloadSize'] == len(PAYLOAD)
    # The fixture fits in one AES block, so CTR counter byte order never diverges.
    decryptor = Cipher(algorithms.AES(bytes(manifest['key'])), modes.CTR(bytes(chunk['iv']))).decryptor()
    assert decryptor.update(response.body()) + decryptor.finalize() == PAYLOAD


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--no-sandbox'])
    context = browser.new_context(base_url=ORIGIN, locale='en-US')
    page = context.new_page()
    page.on('pageerror', lambda error: print('Drop browser error:', error.name, str(error).split('?', 1)[0][:180], flush=True))
    page.on('requestfailed', lambda req: print('Request failed:', urlsplit(req.url).path, req.failure, flush=True))
    # Separate cookie jar for the paired desktop, which authenticates using its certificate.
    device = pw.request.new_context(base_url=ORIGIN)
    state_file = STATE / 'player.json'
    if sys.argv[1] == 'create':
        credentials = {'username': 'playerone', 'password': secrets.token_urlsafe(24)}
        setup(page, credentials)
        sign_in(page, credentials)
        game_id, version_id = import_game(context.request)
        paired = pair_client(context.request, device)
        state_file.write_text(json.dumps([credentials, paired, game_id, version_id]))
    else:
        credentials, paired, game_id, version_id = json.loads(state_file.read_text())
        sign_in(page, credentials)
        assert any(row['game']['id'] == game_id for row in api(context.request, 'admin/library')['results'])
    download(device, paired, game_id, version_id)
    print('Browser sign-in and paired client download passed:', sys.argv[1])
    device.dispose()
    browser.close()
