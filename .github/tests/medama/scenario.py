import os
import re
import uuid
from urllib.request import urlopen
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    root = 'https://' + urlsplit(page.url).netloc
    secret = os.environ.pop('MEDAMA_TEST_PASS')
    initial = phase == 'install'
    if initial:
        # Read the public factory default from the pinned migration, never log it.
        url = 'https://raw.githubusercontent.com/medama-io/medama/e00c4248ffda4541b4c19803377909f1c64cf55d/core/migrations/migrations.go'
        with urlopen(url, timeout=20) as response:
            migration = response.read().decode()
        factory = re.search(r'auth[.]HashPassword[(]"([^"]+)"[)]', migration).group(1)
    page.get_by_label('Username').fill('admin')
    page.locator('input[type=password]').fill(factory if initial else secret)
    page.locator('button[type=submit]').first.click()
    expect(page.get_by_text('My Websites')).to_be_visible(timeout=20000)
    if initial:
        page.get_by_text('Add Website', exact=True).first.click()
        page.get_by_label('Domain Name').fill('example.org')
        page.get_by_label('Domain Name').press('Enter')
        page.wait_for_url('**/example.org*')
        page.goto('/')
    expect(page.get_by_text('example.org', exact=True).first).to_be_visible(timeout=15000)
    remote = page.context.browser.new_context()
    try:
        req = remote.request
        assert req.get(root + '/api/user', max_redirects=0).status in (301,302,303,307,308)
        assert req.get(root + '/script.js', max_redirects=0).ok
        assert req.get(root + '/api/event/ping', max_redirects=0).ok
        hit = dict(e='load', b=str(uuid.uuid4()), u='https://example.org/article', p=True, q=False, t='UTC')
        assert req.post(root + '/api/event/hit', data=hit, max_redirects=0).status == 204
    finally:
        remote.close()
    if initial:
        assert page.request.patch('/api/user', data={'password': secret}).ok
