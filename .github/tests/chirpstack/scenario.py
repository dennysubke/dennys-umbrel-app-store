import os
import re
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/', wait_until='domcontentloaded')
    page.locator('#email').fill('admin')
    page.locator('#password').fill(os.environ.pop('INITIAL_LOGIN'))
    page.locator('button[type=submit]').click()
    page.wait_for_url(re.compile(r'#/tenants/[a-f0-9-]{36}$'))
    tenant = page.url
    if phase == 'install':
        for name, description in [('Orchard north', 'Soil moisture and irrigation'),
                                  ('Greenhouse', 'Temperature and humidity'),
                                  ('River meadow', 'Rainfall and water levels')]:
            page.goto(tenant + '/applications/create')
            page.locator('#name').fill(name)
            page.locator('#description').fill(description)
            page.locator('button[type=submit]').click()
            page.wait_for_url(re.compile(r'/applications/[a-f0-9-]{36}$'))
    page.goto(tenant + '/applications')
    expect(page.get_by_role('link', name='Orchard north')).to_be_visible(timeout=20000)
    expect(page.get_by_role('link', name='Greenhouse')).to_be_visible()
