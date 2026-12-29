from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    for route, heading in [('/add-shows/', 'Trakt cards'), ('/config/search/', 'Search Tasks'), ('/config/media-process/', 'Post-Processing')]:
        page.goto(route)
        expect(page.locator('h3').filter(has_text=heading).first).to_be_visible(timeout=30000)
    page.locator('a[href="#core-component-group2"]').filter(has_text='Episode Naming').first.click()
    expect(page.locator('h3').filter(has_text='Single episode sample').first).to_be_visible()
