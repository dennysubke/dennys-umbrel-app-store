import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    page.goto('/')
    page.locator('input[type=password i]').fill(os.environ.pop('INITIAL_LOGIN'))
    page.locator('button[type=submit]').click()
    expect(page.locator('input[type=password i]')).to_have_count(0, timeout=30000)
    page.goto('/tasks')
    expect(page.get_by_text('field-recordings', exact=True).first).to_be_visible(timeout=30000)
