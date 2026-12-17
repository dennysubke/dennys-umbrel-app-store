"""Use an isolated, credential-free Umbrel fixture. Never contact an AI account."""
from pathlib import Path
import json
import sys
import time
from playwright.sync_api import expect, sync_playwright

host, phase, tmp = sys.argv[1:]
base = 'https://' + host
origin = base + ':3773'
state = Path(tmp, 'browser.json')
expect.set_options(timeout=60000)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin, storage_state=str(state) if phase == 'restart' else None)
    client = ctx.request
    if phase == 'install':
        for path in ('/', '/api/auth/session', '/_harbor/connect'):
            assert client.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
        assert client.post(base + '/trpc/user.login', data={'password':sys.stdin.read()}, headers={'Origin':base}).ok
    page = ctx.new_page()
    active = []
    page.on('websocket', lambda ws: active.append(ws.url.split('?')[0].endswith('/ws')))
    page.goto('/', wait_until='domcontentloaded')
    assert page.evaluate('window.isSecureContext')
    if phase == 'install':
        assert client.get('/api/auth/session').json()['authenticated'] is False
        assert client.get('/_harbor/connect').status == 403
        assert client.post('/_harbor/connect', data={}, headers={'Origin':'https://example.invalid'}).status == 403
        field = page.locator('#password')
        expect(field).to_be_visible()
        field.fill('wrong')
        page.get_by_role('button', name='Pair this browser').click()
        expect(page.locator('output')).to_contain_text('Check the app password')
        time.sleep(1.5)
        password = json.loads(Path(tmp,'details.json').read_text())['credentials']['password']
        field.fill(password)
        with page.expect_response(lambda r:r.url == origin + '/_harbor/connect') as response:
            page.get_by_role('button', name='Pair this browser').click()
        assert response.value.status == 200, response.value.status
        print('Umbrel authentication and app-password pairing passed')
    expect(page.get_by_role('button',name='Set up Codex',exact=True)).to_be_visible()
    expect(page.get_by_role('button',name='Set up Claude',exact=True)).to_be_visible()
    assert any(active)
    assert client.get('/api/auth/session').json()['authenticated'] is True
    if phase == 'install':
        ctx.storage_state(path=str(state))
    print('Codex and Claude setup, WebSocket and browser session verified on', phase)
    browser.close()
