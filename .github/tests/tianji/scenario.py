"""Exercise a real website and the tracker on a disposable GitHub runner only."""
from urllib.parse import urlparse
import re
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    assert version == '2.2.7' and phase in ('install', 'restart')
    origin = page.evaluate('location.origin')
    # The test has its own new database, never a user's account.
    page.goto('/login', wait_until='domcontentloaded')
    page.locator('input#username').fill('admin')
    page.locator('input#password').fill('admin')
    expect(page.get_by_role('button', name='Register', exact=True)).to_have_count(0)
    page.locator('button[type=submit]').filter(has_text='Login').click()
    page.wait_for_url(lambda url: url.startswith(origin + '/') and urlparse(url).path != '/login')
    name = 'Umbrel test journal'
    memory = fixture / 'website-id'
    if phase == 'install':
        page.goto('/website/add', wait_until='domcontentloaded')
        page.locator('input[name=name]').fill(name)
        page.locator('input[name=domain]').fill('example.com')
        page.get_by_role('button', name='Create', exact=True).click()
        page.wait_for_url(re.compile(r'/website/[a-zA-Z0-9_-]{12,}/?$'))
        site = urlparse(page.url).path.strip('/').split('/')[-1]
        memory.write_text(site)
    else:
        site = memory.read_text()
        assert re.fullmatch(r'[a-zA-Z0-9_-]{12,}', site)
        page.goto('/website/' + site, wait_until='domcontentloaded')
    expect(page.get_by_text(name, exact=True).first).to_be_visible()
    guest = page.context.browser.new_context(base_url=origin, user_agent=page.evaluate('navigator.userAgent'))
    try:
        for path in ('/', '/login', '/website/' + site, '/api/auth/session', '/settings/profile'):
            response = guest.request.get(path, max_redirects=0)
            assert response.status in (301, 302, 303, 307, 308) and '/app-auth' in response.headers['location']
        script = guest.request.get('/tracker.js', max_redirects=0)
        assert script.ok and 'javascript' in script.headers.get('content-type', '') and len(script.body()) > 100
        event = {'type': 'event', 'payload': {'website': site, 'hostname': 'example.com', 'url': '/' + phase, 'language': 'en-US', 'screen': '1280x720'}}
        resp = guest.request.post('/api/website/send', data=event, max_redirects=0)
        # Express labels res.send(string) as HTML. Require Tianji's compact
        # session token instead of trusting a MIME hint or accepting a login page.
        assert resp.status == 200, f'single tracker HTTP {resp.status}'
        compact = rb'[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+'
        assert re.fullmatch(compact, resp.body()), 'Unexpected single tracker response'
        batch = guest.request.post('/api/website/batch', data={'events': [event]}, max_redirects=0)
        assert batch.ok and 'json' in batch.headers.get('content-type', '')
        result = batch.json()
        assert result['processed'] == 1 and result['errors'] == 0
        assert re.fullmatch(compact, result['token'].encode('ascii'))
    finally:
        guest.close()
    print(phase, 'Tianji login, website, restricted dashboard and tracker verified')
