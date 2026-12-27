"""Check the admin wizard, bundled web player and persistent library."""
import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    assert api.get('/setup', max_redirects=0).status == 303
    page.goto('/admin')
    expect(page).to_have_title('AudioSilo Admin')
    expect(page.locator('#login-username')).to_be_visible()
    login = api.post('/api/v1/auth/login', data={'username': 'admin', 'password': os.environ['AS_TEST_PASSWORD']})
    assert login.ok
    headers = {'Authorization': 'Bearer ' + login.json()['token']}
    endpoint = '/api/v1/admin/libraries'
    assert api.get(endpoint).status == 401
    if phase == 'install':
        assert api.post(endpoint, headers=headers, data={'name': 'Field Books', 'root': '/library'}).ok
    rows = api.get(endpoint, headers=headers).json()['libraries']
    assert any(r['name'] == 'Field Books' and r['root'] == '/library' for r in rows)
    assert page.goto('/web/').ok
    expect(page.locator('body')).to_contain_text('AudioSilo', timeout=30000)
