from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    name = 'Workshop Notes' if phase == 'restart' else 'Overlook Guide'
    link = page.locator('a.nav').filter(has_text=name)
    expect(link).to_be_visible()
    expect(link).to_have_attribute('href', 'https://github.com/bnlqn/overlook#readme')
    page.locator('button[data-palette]:visible').first.click()
    search = page.locator('#palette-q')
    search.fill('NonexistentServiceXYZ')
    expect(page.locator('#palette-list .pal-empty')).to_be_visible()
    search.fill(name)
    expect(page.locator('#palette-list').get_by_role('option').filter(has_text=name)).to_be_visible()
    search.press('Escape')
    expect(search).not_to_be_visible()
    assert page.request.get('/snapshot').ok