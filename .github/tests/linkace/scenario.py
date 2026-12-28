"""Exercise the stock setup wizard and verify that setup stays locked."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    if phase == 'install':
        page.locator('a[href$="/setup/requirements"]').click()
        page.locator('a[href$="/setup/database"]').click()
        expect(page.locator('#connection')).to_have_value('sqlite')
        expect(page.locator('#db_path')).to_have_value('/data/database.sqlite')
        with page.expect_response(lambda r: r.request.method == 'POST' and r.url.endswith('/setup/database')) as result:
            page.locator('form[action$="/setup/database"] button[type=submit]').click()
        page.wait_for_load_state('domcontentloaded')
        if not page.url.endswith('/setup/account'):
            text = page.locator('body').inner_text().lower()
            markers = ('permission denied', 'already contains', 'already exists', 'no such table',
                       'locked', 'sqlstate', 'not found', 'invalid', 'numeric', 'required',
                       'sqlite3', 'unable to open', 'read-only', 'expired', 'server error', 'csrf',
                       'syntax error', 'column', 'not null', 'could not', 'overwrite', 'failed')
            print('Database POST status', result.value.status, [m for m in markers if m in text],
                  'invalid fields', page.locator('input.is-invalid').evaluate_all('els => els.map(el => el.name)'))
            raise AssertionError('Expected the account setup step')
        password = secrets.token_hex(18) + '!Aa9'
        page.locator('#name').fill('Archivist')
        page.locator('#email').fill('archive@example.org')
        for field in ('password', 'password_confirmation'):
            page.locator('#' + field).fill(password)
        page.locator('form[action$="/setup/account"] button[type=submit]').click()
        page.locator('a[href$="/dashboard"]').first.click()
        page.goto('/lists/create')
        page.locator('.list-form #name').fill('Field guides')
        page.locator('.list-form button[type=submit]').click()
        page.goto('/lists')
        expect(page.locator('.single-list a.title').filter(has_text='Field guides')).to_be_visible()
    response = page.request.get('/setup/start', max_redirects=0)
    assert response.status in (301, 302, 303) and '/setup/' not in response.headers['location']
