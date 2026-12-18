"""Orca Web on a disposable Umbrel host. Do not log pairing data or use provider accounts."""
import json
from pathlib import Path
import sys
import time
from playwright.sync_api import expect, sync_playwright

host, phase, tmp = sys.argv[1:]
base = 'https://' + host
origin = base + ':13035'
expect.set_options(timeout=60000)
with sync_playwright() as pw:
    # Preserve the non-exportable WebCrypto key between the two runs.
    ctx = pw.chromium.launch_persistent_context(str(Path(tmp, 'profile')), base_url=origin)
    client = ctx.request
    if phase == 'install':
        for path in ('/', '/web-index.html', '/_orca/pair'):
            assert client.get(path, max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    assert client.post(base + '/trpc/user.login', data={'password':sys.stdin.read()}, headers={'Origin':base}).ok
    page = ctx.new_page()
    received = []
    def observe(ws):
        if ws.url.startswith('wss://' + host + ':13035/'):
            ws.on('framereceived', lambda _: received.append(True))
    page.on('websocket', observe)
    page.on('pageerror', lambda error: print('UI exception', error.name))
    page.goto('/', wait_until='domcontentloaded')
    assert page.evaluate('window.isSecureContext')
    if phase == 'install':
        assert client.get('/_orca/pair').status == 403
        assert client.post('/_orca/pair', data={}, headers={'Origin':'https://example.invalid'}).status == 403
        field = page.locator('#password')
        expect(field).to_be_visible()
        field.fill('wrong')
        page.get_by_role('button', name='Pair this browser').click()
        expect(page.locator('output')).to_contain_text('Check the app password')
        time.sleep(1.5)
        password = json.loads(Path(tmp,'details.json').read_text())['credentials']['password']
        field.fill(password)
        with page.expect_response(lambda r:r.url == origin + '/_orca/pair') as response:
            page.get_by_role('button', name='Pair this browser').click()
        assert response.value.status == 200, response.value.status
        print('Umbrel authentication and app-password pairing passed')
    for _ in range(120):
        page.wait_for_timeout(500)
        if received and page.evaluate('document.body.innerText.includes("tidal-station") && !location.hash'):
            break
    else:
        print('WebSocket frames received', len(received))
        print('Current view', page.evaluate('location.pathname'))
        print('UI hints', page.evaluate("""['Connect', 'Pair', 'Welcome', 'Error', 'Disconnected',
          'Loading', 'Open project','Add project','Orca'].filter(s=>document.body.innerText.includes(s))"""))
        raise AssertionError('The test Git project did not appear in Orca Web')
    print('Orca Web displayed the Git project via authenticated WSS after', phase)
    ctx.close()
