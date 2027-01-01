import sys, hashlib, hmac
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    owner=sys.stdin.readline().strip()
    assert owner and version=='1.4.0'
    password=hmac.new(owner.encode(), b'isolated profile',hashlib.sha256).hexdigest()[:20]+'Q1!'
    fresh=phase!='restart'
    if fresh:
        page.goto('/setup/welcome',wait_until='domcontentloaded')
        locale=page.locator('#setup-locale-select')
        if locale.input_value()!='en':
            with page.expect_navigation(wait_until='domcontentloaded'):
                locale.select_option('en')
        page.locator('a[href="/setup/admin"]').click()
        page.fill('#display_name','Reel Club')
        page.fill('#password_confirm',password)
    else:
        page.goto('/login',wait_until='domcontentloaded')
    page.fill('#email','cinema@example.org')
    page.fill('#password',password)
    with page.expect_navigation(wait_until='domcontentloaded'):
        page.locator('form:has(#password) button[type=submit]').click()
    page.goto('/admin/settings',wait_until='domcontentloaded')
    def display():
        page.locator('a[data-settings-nav="section-display"]').click()
        page.locator('#display_date_format').wait_for()
    display()
    field=page.locator('#display_date_format')
    if fresh:
        expect(field).to_have_value('fr')
        field.select_option('us')
        with page.expect_navigation(wait_until='domcontentloaded'):
            page.locator('form:has(#display_date_format) button[type=submit]:visible').last.click()
        page.goto('/admin/settings',wait_until='domcontentloaded')
        display()
    expect(field).to_have_value('us')
    export=page.request.get('/admin/settings/export')
    assert export.ok and 'display_date_format' in export.text() and password not in export.text()
