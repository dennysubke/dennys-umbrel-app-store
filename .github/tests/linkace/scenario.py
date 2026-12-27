"""Exercise the stock setup wizard and verify that setup stays locked."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    if phase == 'install':
        page.locator('a[href$="/setup/requirements"]').click()
        page.locator('a[href$="/setup/database"]').click()
        expect(page.locator('#connection')).to_have_value('sqlite')
        expect(page.locator('#db_path')).to_have_value('/data/database.sqlite')
        page.locator('form[action$="/setup/database"] button[type=submit]').click()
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
        expect(page.get_by_text('Field guides', exact=True).first).to_be_visible()
    response = page.request.get('/setup/start', max_redirects=0)
    assert response.status in (301, 302, 303) and '/setup/' not in response.headers['location']
