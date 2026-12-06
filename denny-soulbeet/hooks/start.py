"""Configure a new installation through Soulbeet's API before serving it on the LAN."""

import http.cookiejar
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.request

SERVER = '/app/server/server'
SETUP_URL = 'http://127.0.0.1:19765'
DATA = Path('/data')
ROOT = Path('/music/Soulbeet')


def configure(process, password, api_key):
    client = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
    )

    def api(path, payload=None):
        body = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(SETUP_URL + path, data=body,
                                         headers={'Content-Type': 'application/json'})
        with client.open(request, timeout=10) as response:
            return response.read()

    for _ in range(120):
        if process.poll() is not None:
            raise RuntimeError('Soulbeet stopped during initial setup')
        try:
            api('/healthz')
            break
        except (urllib.error.URLError, TimeoutError):
            time.sleep(1)
    else:
        raise RuntimeError('Soulbeet did not become ready for initial setup')

    # A previous attempt may already have replaced the factory password.
    try:
        api('/api/auth/login', {'username': 'admin', 'password': 'admin'})
    except urllib.error.HTTPError as error:
        if error.code not in (401, 403):
            raise
        api('/api/auth/login', {'username': 'admin', 'password': password})
    else:
        api('/api/users/password', {'current_password': 'admin', 'password': password})

    api('/api/config', {'config': {'slskd_url': 'http://slskd:5030', 'slskd_api_key': api_key}})
    folder = ROOT / 'admin'
    folder.mkdir(parents=True, exist_ok=True)
    api('/api/folders/roots', {'path': str(ROOT)})
    if not any(item['path'] == str(folder) for item in json.loads(api('/api/folders'))):
        api('/api/folders', {'name': 'My music', 'path': str(folder)})


def main():
    password = os.environ.pop('UMBREL_ADMIN_PASSWORD')
    api_key = os.environ.pop('UMBREL_SLSKD_API_KEY')
    pending = DATA / '.umbrel-setup-pending'
    if not (DATA / 'soulbeet.db').exists():
        pending.touch(mode=0o600)
    if pending.exists():
        # Bootstrap locally, independently of any existing Navidrome admin account.
        env = dict(os.environ, IP='127.0.0.1', PORT='19765', NAVIDROME_URL='')
        process = subprocess.Popen([SERVER], env=env)
        try:
            configure(process, password, api_key)
        finally:
            process.terminate()
            process.wait(timeout=25)
        pending.unlink()
    os.execl(SERVER, SERVER)


if __name__ == '__main__':
    main()
