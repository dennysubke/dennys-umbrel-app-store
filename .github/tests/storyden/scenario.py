"""Verify account persistence on the private forum."""
import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    action = 'Register' if phase == 'install' else 'Login'
    page.goto('/' + action.lower(), wait_until='networkidle')
    page.get_by_placeholder('username', exact=True).fill('woodland')
    page.locator('input[type=password]').first.fill(os.environ.pop('DEN_TEST_PASS'))
    page.get_by_role('button', name=action, exact=True).click()
    expect(page.get_by_role('button', name='Account menu')).to_be_visible()
    assert page.request.get('/api/accounts').json()['handle'] == 'woodland'
