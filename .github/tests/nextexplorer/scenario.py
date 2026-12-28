"""Exercise the local account and the dedicated Files volume."""
import secrets
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    status = api.get('/api/auth/status').json()
    assert status['authEnabled'] and status['authMode'] == 'local'
    assert status['requiresSetup'] == (phase == 'install')
    if phase == 'install':
        page.locator('form input[type=email]').fill('editor@example.org')
        secret = secrets.token_hex(18) + 'Aa9!'
        for i in range(2):
            page.locator('form input[type=password]').nth(i).fill(secret)
        with page.expect_response('**/api/auth/setup') as response:
            page.locator('form button[type=submit]').click()
        assert response.value.status == 201
        assert api.get('/api/auth/status').json()['authenticated']
        u = urlsplit(page.url)
        created = api.post('/api/files/folder', data={'path': 'Workspace', 'name': 'Sketchbook'},
                           headers={'Origin': f'{u.scheme}://{u.netloc}', 'X-Requested-With': 'XMLHttpRequest'})
        assert created.ok, created.status
        page.goto('/browse/Workspace')
        expect(page.get_by_text('Sketchbook', exact=True).first).to_be_visible()
