"""Exercise the real web setup, login, library and byte-range streaming over Umbrel HTTPS."""
import json
import secrets
import time
from urllib.parse import urlsplit
from uuid import UUID


def verify(page, phase, fixture, version):
    api = page.context.request
    origin = page.evaluate('location.origin')
    assert urlsplit(origin).scheme == 'https' and urlsplit(origin).port == 6686
    assert page.locator('meta[name="application-name"]').get_attribute('content') == 'Prismedia'

    def get(path, **params):
        r = api.get(path, params=params, max_redirects=0)
        assert r.status == 200 and 'json' in r.headers.get('content-type', ''), (path, r.status)
        return r.json()

    health = get('/api/health')
    assert health['status'] == 'ok' and health['runtime'] == 'dotnet' and health['version'] == version
    state = fixture / 'admin.json'
    user = 'libraryowner'
    label = 'Umbrel audio test'
    music = '/media/music'
    setup = get('/api/auth/setup-status')
    assert setup['needsSetup'] is (phase == 'install')
    assert api.get('/api/libraries', max_redirects=0).status == 401
    if phase == 'install':
        pwd = secrets.token_urlsafe(27) + 'Q7!'
        page.get_by_role('button', name='Begin', exact=True).click()
        page.locator('input[autocomplete="username"]').fill(user)
        fields = page.locator('input[autocomplete="new-password"]')
        fields.nth(0).fill(pwd)
        fields.nth(1).fill(pwd)
        page.get_by_role('button', name='Create administrator').click()
        page.get_by_role('button', name='Enter Prismedia').wait_for()
        assert get('/api/auth/setup-status')['needsSetup'] is False
        response = api.post('/api/libraries', headers={'Origin': origin}, max_redirects=0,
                            data={'label': label, 'path': music, 'enabled': True, 'recursive': True,
                                  'scanAudio': True, 'scanBooks': False, 'scanImages': False,
                                  'scanVideos': False, 'isNsfw': False, 'autoIdentify': False})
        assert response.status == 200, response.status
        root = str(UUID(response.json()['id']))
        state.touch(mode=0o600, exist_ok=False)
        state.write_text(json.dumps([pwd, root]))
    else:
        pwd, root = json.loads(state.read_text())
        page.locator('input[autocomplete="username"]').fill(user)
        page.locator('input[autocomplete="current-password"]').fill(pwd)
        with page.expect_response(lambda r: urlsplit(r.url).path == '/api/auth/login' and r.request.method == 'POST') as login:
            page.locator('form button[type="submit"]').click()
        assert login.value.ok
    me = get('/api/auth/me')
    assert me['username'] == user and me['enabled']
    library, = [r for r in get('/api/libraries') if r['id'] == root]
    assert library['path'] == music and library['label'] == label and library['scanAudio']
    for _ in range(45):
        if get('/api/health/worker')['status'] == 'online':
            break
        time.sleep(2)
    else:
        raise AssertionError('No fresh worker heartbeat')
    entries = get('/api/files/children', rootId=root)['entries']
    track, = [e for e in entries if e['name'] == 'silence.wav']
    audio = api.get('/api/files/content', params={'rootId': root, 'path': track['path']},
                    headers={'Range': 'bytes=0-43'}, max_redirects=0)
    assert audio.status == 206 and audio.body() == (fixture / 'silence.wav').read_bytes()[:44]
    print(f'{phase}: Prismedia {version}, login, worker, saved library and WAV range verified')
