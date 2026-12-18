"""Exercise the actual Umbrel proxy and Shelfmark wizard without download credentials."""
import sys
from playwright.sync_api import expect, sync_playwright

host, phase = sys.argv[1:]
base = 'https://' + host
origin = base + ':13036'
expect.set_options(timeout=45000)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin)
    client = ctx.request
    for path in ('/', '/api/config', '/api/onboarding', '/socket.io/?EIO=4&transport=polling'):
        response = client.get(path, max_redirects=0)
        assert response.status in (302, 303, 307, 308, 401, 403), (path, response.status)
    assert client.post(base + '/trpc/user.login', data={'password': sys.stdin.read()},
                       headers={'Origin': base}).ok
    page = ctx.new_page()
    received = []

    def observe(ws):
        if ws.url.startswith('wss://' + host + ':13036/socket.io/'):
            ws.on('framereceived', lambda _: received.append(True))

    page.on('websocket', observe)
    page.on('pageerror', lambda error: print('UI exception', error.name))
    page.goto('/', wait_until='domcontentloaded')
    assert page.evaluate('window.isSecureContext')
    if phase == 'install':
        assert client.get('/api/onboarding').json()['complete'] is False
        expect(page.get_by_text('Welcome to Shelfmark', exact=True)).to_be_visible()
        next_button = page.get_by_role('button', name='Next', exact=True)
        next_button.click()
        expect(page.get_by_role('heading', name='Metadata Provider', exact=True).first).to_be_visible()
        hardcover = page.get_by_text('Hardcover (Recommended)', exact=True)
        if hardcover.is_visible():
            hardcover.click()
            page.get_by_text('Open Library', exact=True).click()
        expect(page.get_by_text('Open Library', exact=True).first).to_be_visible()
        next_button.click()
        with page.expect_response(lambda r: r.url == origin + '/api/onboarding' and r.request.method == 'POST') as saved:
            page.get_by_role('button', name='Finish Setup').click()
        assert saved.value.ok and saved.value.json()['success']
        print('Completed Universal search setup with Open Library')
    expect(page.locator('input[type="search"]:visible').first).to_be_visible()
    assert client.get('/api/onboarding').json()['complete'] is True
    provider = client.get('/api/metadata/config').json()
    assert provider['provider'] == 'openlibrary' and provider['enabled']
    assert client.get('/api/status').ok
    for _ in range(60):
        if received:
            break
        page.wait_for_timeout(500)
    assert received, 'No authenticated WebSocket frames'
    print('Umbrel login, Shelfmark search UI, metadata settings, activity API and WebSocket passed after', phase)
    browser.close()
