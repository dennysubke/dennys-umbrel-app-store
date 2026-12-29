from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    for route, heading in [('/add-shows/', 'Trakt cards'), ('/config/search/', 'Search Tasks'), ('/config/media-process/', 'Post-Processing')]:
        page.goto(route)
        expect(page.locator('h3').filter(has_text=heading).first).to_be_visible(timeout=30000)
    page.locator('a[href="#core-component-group2"]').filter(has_text='Episode Naming').first.click()
    expect(page.locator('h3').filter(has_text='Single episode sample').first).to_be_visible()
    if phase == 'restart':
        page.wait_for_timeout(1500)
        page.screenshot(path='shots/3.png')
        for n, route in enumerate(['/add-shows/', '/config/search/'], 1):
            page.goto(route)
            page.wait_for_timeout(1900)
            page.screenshot(path=f'shots/{n}.png')
