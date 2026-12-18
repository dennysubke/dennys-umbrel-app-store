"""Exercise the actual Umbrel proxy and Shelfmark wizard without download credentials."""
import json
from pathlib import Path
import secrets
import sys
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

host, phase, fixture = sys.argv[1:]
initial = json.loads(Path(fixture, "details.json").read_text())["credentials"]["password"]
changed = Path(fixture, "changed")
owner = sys.stdin.read()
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
    assert client.post(base + '/trpc/user.login', data={'password': owner},
                       headers={'Origin': base}).ok
    auth = client.get('/api/auth/check').json()
    assert auth['auth_mode'] == 'builtin' and not auth['authenticated']
    assert client.get('/api/admin/users').status == 401
    page = ctx.new_page()
    received = []

    def observe(ws):
        if ws.url.startswith('wss://' + host + ':13036/socket.io/'):
            ws.on('framereceived', lambda _: received.append(True))

    page.on('websocket', observe)
    errors = []

    def observe_response(response):
        url = urlsplit(response.url)
        if response.status >= 400 and url.hostname == host:
            print('HTTP', response.status, response.request.method, url.path)

    def report_error(error):
        errors.append(error.name)
        print('UI exception', error.name, error.message[:180])

    page.on('response', observe_response)
    page.on('pageerror', report_error)
    page.goto('/', wait_until='domcontentloaded')
    assert page.evaluate('window.isSecureContext')
    page.locator('input[name="username"]').fill('admin')
    page.locator('input[name="password"]').fill(initial if phase == 'install' else changed.read_text())
    with page.expect_response(lambda r: r.url == origin + '/api/auth/login') as login:
        page.locator('button[type="submit"]').click()
    assert login.value.ok
    assert client.get('/api/auth/check').json()['is_admin']
    print('Local administrator login passed after', phase)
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
    for path in ('/api/status', '/api/settings', '/api/admin/users', '/api/activity/snapshot', '/api/request-policy'):
        response = client.get(path)
        assert response.ok, (path, response.status)
    if phase == 'install':
        # Use a second authenticated browser session for a reader with no admin privileges.
        credentials = {'username': 'reader', 'password': secrets.token_hex(18)}
        assert client.post('/api/admin/users', data={**credentials, 'role': 'user'}).status == 201
        reader = pw.request.new_context(base_url=origin)
        assert reader.post(base + '/trpc/user.login', data={'password': owner},
                           headers={'Origin': base}).ok
        assert reader.post('/api/auth/login', data=credentials).ok
        assert reader.get('/api/admin/users').status == 403
        assert reader.get('/api/request-policy').json()['requests_enabled']
        req = reader.post('/api/requests', data={
            'book_data': {'title': 'A Christmas Carol', 'author': 'Charles Dickens',
                          'content_type': 'ebook', 'provider': 'openlibrary', 'provider_id': 'OL71004W'},
            'context': {'source': '*', 'content_type': 'ebook', 'request_level': 'book'},
        })
        assert req.status == 201 and req.json()['status'] == 'pending', req.status
        reader.dispose()
    pending = client.get('/api/admin/requests?status=pending').json()
    assert len(pending) == 1 and pending[0]['book_data']['title'] == 'A Christmas Carol'
    print('Reader request in the administrator queue after', phase)
    if phase == 'restart':
        # One anonymous metadata lookup. Do not fetch a release or any book files.
        result = client.get('/api/metadata/search', params={'query': 'Pride and Prejudice', 'limit': 3},
                            timeout=60000)
        if result.ok:
            books = result.json()['books']
            print('Live Open Library catalog results:', len(books))
        else:
            print('Open Library lookup returned HTTP', result.status)
    for _ in range(60):
        if received:
            break
        page.wait_for_timeout(500)
    assert received, 'No authenticated WebSocket frames'
    print('Umbrel login, Shelfmark search UI, metadata settings, activity API and WebSocket passed after', phase)
    assert not errors, errors
    page.close()
    if phase == 'install':
        admin = next(u for u in client.get('/api/admin/users').json() if u['username'] == 'admin')
        changed.write_text(secrets.token_hex(18))
        assert client.put('/api/admin/users/' + str(admin['id']), data={'password': changed.read_text()}).ok
        print('Changed the administrator password before restarting')
    browser.close()
