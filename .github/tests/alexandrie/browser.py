"""Exercise Alexandrie through the installed app's browser origin before and after restart."""
import base64
import io
import json
import os
import secrets
import sys
import time
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

root = Path(os.environ['RUNNER_TEMP']) / 'alexandrie-test'
origin = (root / 'origin').read_text().strip()
mode = sys.argv[1]
state_path = root / 'account.json'
state = {'username': 'umbrelreader', 'password': secrets.token_hex(14)} if mode == 'write' else json.loads(state_path.read_text())
marker = 'A Markdown note saved on Umbrel.'
attachment = 'Alexandrie attachment persistence check.'

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(args=[f'--host-resolver-rules=MAP {urlsplit(origin).hostname} 127.0.0.1'])
    page = browser.new_page(ignore_https_errors=True, locale='en-US')
    page.set_default_timeout(60000)
    page.on('requestfailed', lambda req: print('Failed API request:', req.method, urlsplit(req.url).path, req.failure, flush=True) if '/api/' in req.url else None)
    page.on('pageerror', lambda error: print('Browser error:', str(error)[:250], flush=True))
    # The login form is server-rendered. Wait until Nuxt attaches its handlers
    # before clicking links or submitting the displayed fields on a cold start.
    def hydrated():
        page.wait_for_function("""() => {
          const nuxt = document.getElementById('__nuxt')?.__vue_app__?.config.globalProperties.$nuxt;
          return nuxt && !nuxt.isHydrating;
        }""")
        actual = page.evaluate("document.getElementById('__nuxt').__vue_app__.config.globalProperties.$nuxt.$config.public.baseApi")
        assert actual == origin, f'The frontend advertised a different API origin: {actual}'

    page.goto('http://127.0.0.1:8294/login', wait_until='domcontentloaded')
    hydrated()
    assert page.url.startswith(origin + '/'), 'The browser opened a different origin from the gateway'
    if mode == 'write':
        page.locator('a[href$="/signup"]').first.click()
        page.wait_for_url('**/signup')
        # Both views have username and password fields. Wait for the sign-up form
        # to mount before typing, or Vue can discard values entered on the old form.
        page.locator('#confirmPassword').wait_for()
        hydrated()
        page.locator('#username').fill(state['username'])
        page.locator('#password').fill(state['password'])
        page.locator('#confirmPassword').fill(state['password'])
        with page.expect_response(lambda r: r.url == origin + '/api/users' and r.request.method == 'POST') as signup:
            page.locator('form button.btn').click()
        assert signup.value.status == 201, 'Sign-up failed'
        page.wait_for_url('**/login')
        page.locator('#confirmPassword').wait_for(state='detached')
    page.locator('#username').fill(state['username'])
    page.locator('#password').fill(state['password'])
    with page.expect_response(lambda r: r.url == origin + '/api/auth' and r.request.method == 'POST') as login:
        page.locator('form button.btn').click()
    assert login.value.ok, 'Browser login failed'
    page.wait_for_url(lambda url: urlsplit(url).path == '/dashboard' or urlsplit(url).path.startswith('/dashboard/'), wait_until='domcontentloaded')
    cookies = {c['name']: c for c in page.context.cookies()}
    assert all(cookies[key]['secure'] and cookies[key]['httpOnly'] for key in ('Authorization', 'RefreshToken'))

    def api(path, body=None):
        return page.evaluate('''async ([path, body]) => {
          const options = body === null ? {} : {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(body)};
          const response = await fetch('/api/' + path, options);
          const data = await response.json();
          if (!response.ok || data.status !== 'success') throw Error(path + ' returned ' + response.status + ': ' + data.message);
          return data.result;
        }''', [path, body])

    if mode == 'write':
        note = api('nodes', {'name': 'Umbrel notebook', 'role': 3, 'content': marker, 'accessibility': 1})
        state['note'] = note['id']
        upload = page.evaluate('''async (text) => {
          const form = new FormData();
          form.append('file', new File([text], 'umbrel.txt', {type:'text/plain'}));
          const res = await fetch('/api/resources', {method:'POST', body:form});
          if (!res.ok) throw Error('Upload returned ' + res.status);
          return (await res.json()).result;
        }''', attachment)
        state['attachment'] = '/alexandrie/' + str(upload['user_id']) + '/' + upload['metadata']['transformed_path']
        state_path.write_text(json.dumps(state))
    assert api('nodes/' + str(state['note']))['node']['content'] == marker
    assert page.evaluate('async path => (await fetch(path)).text()', state['attachment']) == attachment

    if mode == 'read':
        job_id = api('backup', {'include_documents': True, 'include_files': True, 'include_metadata': True})['job_id']
        for _ in range(60):
            job = api('backup/' + job_id)
            if job['status'] in ('completed', 'failed'):
                break
            time.sleep(1)
        assert job['status'] == 'completed', job.get('error', job['status'])
        url = urlsplit(job['download_url'])
        assert url.scheme == 'https' and 'https://' + url.netloc == origin and url.path.startswith('/alexandrie-backups/')
        archive = page.evaluate('''async url => {
          const r = await fetch(url);
          if (!r.ok) throw Error('Signed backup returned ' + r.status);
          return btoa(String.fromCharCode(...new Uint8Array(await r.arrayBuffer())));
        }''', job['download_url'])
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(archive))) as z:
            assert 'manifest.json' in z.namelist()
            assert any(z.read(name) == attachment.encode() for name in z.namelist())
        assert page.evaluate('async path => (await fetch(path)).status', url.path) == 403
    browser.close()
