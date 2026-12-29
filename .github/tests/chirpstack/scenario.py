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
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1330, 'height': 637})

        def shoot(n):
            page.wait_for_timeout(850)
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        page.wait_for_timeout(3000)
        shoot(1)
        page.get_by_role('link', name='Orchard north').click()
        page.locator('a[href$="/integrations"]').first.click()
        page.wait_for_timeout(2400)
        shoot(2)
        page.goto(tenant + '/device-profiles/create')
        page.locator('#name').fill('Orchard moisture sensor')
        page.locator('#description').fill('Soil moisture and temperature at the roots of the apple trees')
        page.locator('#description').blur()
        shoot(3)
