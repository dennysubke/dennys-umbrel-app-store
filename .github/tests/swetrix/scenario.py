import os
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    origin = page.evaluate('location.origin')
    record = fixture / '.analytics'
    first = phase == 'install'
    if first:
        record.touch(mode=0o600)
        record.write_text(secrets.token_hex(18))
    user = {'email': 'studio@example.org', 'password': record.read_text()}

    def form(path, fields):
        res = api.post(path + '.data', form=fields, headers={'Origin': origin}, max_redirects=0)
        assert 200 <= res.status < 400, (path, res.status)
        return res

    form('/signup' if first else '/login', user)
    if first:
        form('/onboarding', {'intent': 'create-project', 'name': 'Vinyl studio'})
        form('/onboarding', {'intent': 'complete-onboarding'})
    page.goto('/dashboard', wait_until='domcontentloaded')
    expect(page.get_by_text('Vinyl studio', exact=True).first).to_be_visible()
    href = page.locator('a[href*="/projects/"]').first.get_attribute('href')
    pid = href.split('/projects/')[-1].split('?')[0].strip('/')
    assert pid and '/' not in pid
    visitor = page.context.browser.new_context(
        base_url=origin, user_agent='Mozilla/5.0 (X11; Linux x86_64; rv:135.0) Gecko/20100101 Firefox/135.0')
    try:
        res = visitor.request.post('/backend/v1/log',
                                   data={'pid': pid, 'pg': '/records', 'lc': 'en-GB', 'tz': 'Europe/London'},
                                   headers={'Origin': 'https://studio.example.org'}, max_redirects=0)
        assert res.ok, res.status
        assert visitor.request.get('/backend/v1/project', max_redirects=0).status in (301, 302, 303, 307, 308)
    finally:
        visitor.close()
