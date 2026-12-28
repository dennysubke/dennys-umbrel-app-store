"""Sign in through the UI and check folder persistence."""
import os
import re
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    assert api.get('/api/ready').json()['status'] == 'ok'
    page.goto('/auth/login?redirect_url=/folders/')
    page.locator('input[name=username]').fill('admin')
    page.locator('input[name=password]').fill(os.environ['VAULT_TEST_PASSWORD'])
    page.locator('form button[type=submit]').click()
    page.wait_for_url(re.compile(r'/folders/?$'))
    if phase == 'install':
        u = urlsplit(page.url)
        r = api.post('/api/v1/folders', headers={'Origin': f'{u.scheme}://{u.netloc}'},
                     data={'name': 'Celestial maps', 'description': 'Observations', 'isNSFW': False})
        assert r.ok, r.status
        page.reload()
    expect(page.get_by_text('Celestial maps', exact=True).first).to_be_visible()
