"""Exercise local identity and a saved financial institution through nginx."""
import os
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = 'https://' + urlsplit(page.url).netloc + '/api/'
    expect(page.locator('input[type="password"]').first).to_be_visible()
    auth = dict(email='alex@example.org', password=os.environ['BUDGET_TEST_PASSWORD'])
    if phase == 'install':
        r = page.request.post(api + 'register', data=auth)
        assert r.ok, r.status
    r = page.request.post(api + 'login?rememberMe=true', data=auth)
    assert r.ok, r.status
    bank = 'Harbor Credit Union'
    if phase == 'install':
        r = page.request.post(api + 'institution', data=dict(name=bank))
        assert r.ok, r.status
    r = page.request.get(api + 'institution')
    assert r.ok and any(i['name'] == bank for i in r.json()), r.status
    page.reload()
    expect(page.get_by_text('Dashboard', exact=True).first).to_be_visible()
