"""Check local Cypht authentication without connecting a mail provider."""
import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.locator('input[name=username]').fill('admin')
    page.locator('input[name=password]').fill(os.environ.pop('CYPHT_TEST_PASS'))
    page.locator('input#login').click()
    expect(page.locator('.logout_link').first).to_be_attached()
    assert not page.locator('form.login_form').count()
    page.goto('/?page=compose')
    expect(page.locator('input[name=subject], input#compose_subject, input[name=compose_subject]').first).to_be_visible()
