"""Verify local login and persistence without probing any external service."""
import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    assert api.get('/api/v2/health').ok
    page.goto('/login')
    page.locator('input[name=username]').fill('admin')
    page.locator('input[name=password]').fill(os.environ.pop('KUVASZ_TEST_PASS'))
    page.get_by_test_id('login-submit-button').click()
    expect(page.get_by_test_id('dashboard-title')).to_be_visible()
    url = '/api/v2/http-monitors'
    if phase == 'install':
        r = api.post(url, headers={'Origin': page.evaluate('location.origin')}, data={
            'name': 'Local health', 'uptimeCheckInterval': 120, 'enabled': False,
            'url': 'http://127.0.0.1:8080/api/v2/health', 'sslCheckEnabled': False})
        assert r.status == 201, r.status
        (fixture / 'monitor').write_text(str(r.json()['id']))
    monitor = api.get(url + '/' + (fixture / 'monitor').read_text()).json()
    assert monitor['name'] == 'Local health' and not monitor['enabled']
