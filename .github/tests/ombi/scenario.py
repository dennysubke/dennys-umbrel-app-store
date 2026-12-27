"""Complete local SQLite setup and verify that the wizard stays closed."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    wizard = '/api/v1/Status/Wizard'
    if phase == 'install':
        assert page.request.get(wizard).json()['result'] is False
        for step in ('Welcome', 'Database', 'MediaServer'):
            page.locator(f'[data-test=next{step}]').click()
        secret = secrets.token_hex(18) + '!Aa9'
        page.locator('#adminUsername').fill('Cinema')
        page.locator('#adminPassword').fill(secret)
        page.locator('[data-test=nextLocalUser]').click()
        page.locator('#applicationname').fill('Film Club')
        page.locator('[data-test=nextOmbiConfig]').click()
        page.locator('#finishWizard').click()
        page.locator('#username-field').fill('Cinema')
        page.locator('#password-field').fill(secret)
        page.locator('[data-cy=OmbiButton]').click()
        page.wait_for_url('**/discover')
        page.goto('/requests-list', wait_until='domcontentloaded')
        expect(page.get_by_text('Manage your requests', exact=True)).to_be_visible()
    else:
        expect(page.locator('#username-field')).to_be_visible()
    expect(page).to_have_title('Film Club')
    assert page.request.get(wizard).json()['result'] is True
