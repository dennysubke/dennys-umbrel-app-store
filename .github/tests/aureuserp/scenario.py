from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/admin/login')
    page.wait_for_function('!!window.Livewire && Livewire.all().length > 0')
    page.locator('input[type=email]').first.fill('admin@example.org')
    page.locator('input[type=password]').first.fill((fixture / 'owner').read_text().strip())
    page.locator('input[type=password]').first.press('Enter')
    page.wait_for_url(lambda url: '/admin/login' not in url)
    company = 'Copperline Supply'

    def add_company(name):
        page.goto('/admin/companies/create')
        page.wait_for_function('!!window.Livewire && Livewire.all().length > 0')
        page.locator('input[id="form.name"]').fill(name)
        page.locator('button[x-data="filamentFormButton"]').first.click()
        page.wait_for_url(lambda url: '/create' not in url)

    if phase == 'install':
        add_company(company)
    page.goto('/admin/companies')
    expect(page.locator('table').first).to_contain_text(company)
    if phase == 'install':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1570, 'height': 750})

        def shot(n):
            page.mouse.move(2, 2)
            page.wait_for_timeout(2300)
            assert not page.locator('input[type=password]').count()
            assert (fixture / 'owner').read_text().strip() not in page.locator('body').inner_text()
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        for name in ['Northwood Textiles', 'Rosewood Ceramics', 'Summit Lighting']:
            add_company(name)
        for n, route in enumerate(['companies', 'plugins', 'users'], 1):
            page.goto('/admin/' + route)
            page.wait_for_function('!!window.Livewire && Livewire.all().length > 0')
            shot(n)
