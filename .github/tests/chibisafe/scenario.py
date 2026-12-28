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
    page.wait_for_url(lambda url: urlsplit(url).path.rstrip('/') == '/folders')
    if phase == 'install':
        page.get_by_role('button', name=re.compile('^Create Folder$', re.I)).first.click()
        page.locator('input[name=name]').fill('Celestial maps')
        page.get_by_role('button', name='Create', exact=True).click()
    expect(page.get_by_text('Celestial maps', exact=True).first).to_be_visible()
