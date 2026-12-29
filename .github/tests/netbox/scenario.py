import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    page.goto('/login/')
    page.locator('#id_username').fill('admin')
    page.locator('#id_password').fill(os.environ.pop('INITIAL_LOGIN'))
    page.locator('#id_password').press('Enter')
    expect(page.locator('#id_password')).to_have_count(0, timeout=30000)
    page.goto('/dcim/sites/')
    expect(page.locator('body')).to_contain_text('Beacon Point')
    page.goto('/ipam/prefixes/')
    expect(page.locator('body')).to_contain_text('192.0.2.0/24')
    if phase == 'restart':
        for n, route in enumerate(['/dcim/sites/', '/dcim/racks/', '/ipam/prefixes/'], 1):
            page.goto(route)
            page.wait_for_timeout(1600)
            page.screenshot(path=f'shots/{n}.png')
