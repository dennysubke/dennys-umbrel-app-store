import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    email = 'alex@example.org'
    secret = os.environ.pop('DASHWISE_TEST_PASS')
    if phase == 'install':
        page.get_by_role('button', name='Sign Up', exact=True).click()
        page.get_by_placeholder('John Doe').fill('Alex')
        page.get_by_placeholder('me@example.com').fill(email)
        page.locator('input[type=password]').first.fill(secret)
        page.locator('input[type=password]').last.fill(secret)
        page.locator('button[type=submit]').click()
    else:
        page.goto('/auth/login')
    page.wait_for_url('**/auth/login')
    page.locator('input[type=email]').fill(email)
    page.locator('input[type=password]').fill(secret)
    page.locator('button[type=submit]').click()
    if phase == 'install':
        page.wait_for_url('**/onboarding')
        page.get_by_role('button', name='Skip', exact=True).click()
    page.wait_for_url('**/home')
    expect(page.get_by_text('Hello', exact=True).first).to_be_visible(timeout=20000)
    page.goto('/settings/links')
    expect(page.get_by_text('GitHub', exact=True).first).to_be_visible(timeout=20000)
