"""Exercise the local sign-in and the interactive Blazor account editor."""
import os
import re
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    origin = 'https://' + urlsplit(page.url).netloc
    page.goto(origin + '/account')
    page.wait_for_url(origin + '/login**')
    form = page.locator('form[action="/auth/login"]')
    form.locator('input:not([type=hidden]):not([type=password]):visible').first.fill('admin')
    form.locator('input[type=password]').fill(os.environ['OB_TEST_PASSWORD'])
    form.locator('button[type=submit]').click()
    page.wait_for_url(re.compile(re.escape(origin) + r'/(?!login|auth/).*'))
    if urlsplit(page.url).path != '/account':
        page.goto(origin + '/account')
    new = page.get_by_role('button', name=re.compile('New account', re.I))
    expect(new).to_be_visible(timeout=30000)
    name = 'Household checking'
    if phase == 'install':
        new.click()
        entry = page.locator('.mud-dialog input:visible').first
        entry.fill(name)
        entry.press('Tab')
        page.locator('.mud-dialog button').filter(has_text=re.compile('Save', re.I)).click()
    expect(page.locator('.card-account').get_by_text(name, exact=True)).to_be_visible(timeout=20000)
