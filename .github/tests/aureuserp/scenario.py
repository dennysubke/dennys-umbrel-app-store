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
