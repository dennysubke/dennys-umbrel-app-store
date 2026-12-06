"""Exercise the installed services with a locally generated, tagged test recording."""

import hashlib
import http.cookiejar
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import wave

from mutagen.id3 import TALB, TPE1, TIT2
from mutagen.wave import WAVE

WEB = 'http://127.0.0.1:9765'
NAV = 'http://navidrome_server_1:4533'
LISTENER = {'username': 'listener', 'password': 'disposable-navidrome-listener'}
CHANGED = 'disposable-changed-soulbeet-password'


def session():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def request(client, url, payload=None, headers=None):
    data = json.dumps(payload).encode() if payload is not None else None
    message = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json', **(headers or {})})
    with client.open(message, timeout=15) as result:
        return result.read()


def rejected(client, url, payload=None):
    try:
        request(client, url, payload)
    except urllib.error.HTTPError as error:
        assert error.code in (401, 403), (url, error.code)
    else:
        raise AssertionError(f'Unexpected access to {url}')


def subsonic(client, method, **values):
    salt = 'test-fixture'
    token = hashlib.md5((LISTENER['password'] + salt).encode()).hexdigest()
    params = dict(u=LISTENER['username'], t=token, s=salt, v='1.16.1', c='umbrel-ci', f='json', **values)
    result = request(client, NAV + '/rest/' + method + '?' + urllib.parse.urlencode(params))
    if method == 'stream.view':
        return result
    response = json.loads(result)['subsonic-response']
    assert response['status'] == 'ok', (method, response.get('error'))
    return response


def import_tone():
    source = Path('/downloads/umbrel-ci-tone.wav')
    with wave.open(str(source), 'wb') as audio:
        audio.setparams((1, 2, 8000, 0, 'NONE', 'uncompressed'))
        audio.writeframes(b''.join(struct.pack('<h', int(2000 * math.sin(i * 2 * math.pi * 440 / 8000))) for i in range(8000)))
    song = WAVE(source)
    song.add_tags()
    for tag in [TIT2(text='Umbrel Test Tone'), TPE1(text='Soulbeet CI'), TALB(text='Installation Test')]:
        song.tags.add(tag)
    song.save()
    subprocess.run(['beet', '-c', '/app/beets_config.yaml', '-l', '/tmp/ci-beets.db', '-d', '/music/Soulbeet/admin',
                    'import', '-A', '-q', '-s', str(source)], check=True)
    assert any(Path('/music/Soulbeet/admin').rglob('*.wav'))


def verify(mode):
    admin = session()
    password = os.environ['SOULBEET_TEST_PASSWORD']
    if mode == 'first':
        request(admin, NAV + '/auth/createAdmin', LISTENER)
        rejected(admin, WEB + '/api/folders')
        rejected(admin, WEB + '/api/auth/login', {'username': 'admin', 'password': 'admin'})
    else:
        rejected(admin, WEB + '/api/auth/login', {'username': 'admin', 'password': password})
    creds = {'username': 'admin', 'password': password if mode == 'first' else CHANGED}
    assert json.loads(request(admin, WEB + '/api/auth/login', creds))['role'] == 'admin'
    folders = json.loads(request(admin, WEB + '/api/folders'))
    assert [f['path'] for f in folders] == ['/music/Soulbeet/admin'], folders
    cfg = json.loads(request(admin, WEB + '/api/config'))
    assert cfg['slskd_url'] == 'http://slskd:5030'
    url = cfg['slskd_url'] + '/api/v0/transfers/downloads'
    rejected(session(), url)
    assert isinstance(json.loads(request(session(), url, headers={'X-API-Key': cfg['slskd_api_key']})), list)
    listener = session()
    profile = json.loads(request(listener, WEB + '/api/auth/login', LISTENER))
    assert profile['role'] == 'user' and profile['navidrome_status'] == 'Connected', profile
    rejected(listener, WEB + '/api/config')
    for _ in range(30):
        health = json.loads(request(listener, WEB + '/api/system/health'))
        if health['importer']['level'] == 'Ready' and health['navidrome_online']:
            break
        time.sleep(1)
    else:
        raise AssertionError('beets or Navidrome did not become ready')
    if mode == 'first':
        import_tone()
        subsonic(listener, 'startScan.view')
    for _ in range(45):
        tracks = subsonic(listener, 'search3.view', query='Umbrel Test Tone')['searchResult3'].get('song', [])
        track = next((t for t in tracks if t['title'] == 'Umbrel Test Tone' and t['artist'] == 'Soulbeet CI'), None)
        if track:
            break
        time.sleep(1)
    else:
        raise AssertionError('Navidrome could not index the beets import')
    audio = subsonic(listener, 'stream.view', id=track['id'], format='raw')
    assert audio[:4] == b'RIFF' and len(audio) > 16000
    if mode == 'first':
        request(admin, WEB + '/api/users/password', {'current_password': password, 'password': CHANGED})
    print(mode, 'passed: sign-in, permissions, slskd API, library, tags, Navidrome scan and streaming')


if __name__ == '__main__':
    verify(sys.argv[1])
