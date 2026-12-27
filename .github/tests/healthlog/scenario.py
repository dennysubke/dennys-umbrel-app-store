"""Claim the first account and sign in again after a full restart."""
import os
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    url = urlsplit(page.url)
    assert url.scheme == 'https'
    base = 'https://' + url.netloc
    expect(page.locator('body')).to_be_visible()
    auth = base + '/api/auth/'
    data = dict(email='alex@example.org', password=os.environ['HEALTHLOG_TEST_PASSWORD'])
    headers = {'Origin': base, 'Referer': base + '/'}
    if phase == 'install':
        data.update(username='alextest', timezone='UTC', setupToken=os.environ['HEALTHLOG_TEST_SETUP'])
        response = page.request.post(auth + 'register', headers=headers, data=data)
        assert response.status == 201, response.status
    else:
        response = page.request.post(auth + 'login', headers=headers, data=data)
        assert response.status == 200, response.status
    me = page.request.get(auth + 'me', headers=headers)
    assert me.status == 200, me.status
    assert me.json()['data']['username'] == 'alextest'
    assert me.json()['data']['role'] == 'ADMIN'
    view = page.context.new_page()
    assert view.goto(base + '/', wait_until='domcontentloaded').ok
    expect(view.locator('body')).to_contain_text(' ', timeout=30000)
    assert 'Application error' not in view.locator('body').inner_text()
