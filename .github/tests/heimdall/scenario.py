from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width': 1440, 'height': 704})
    target = 'https://example.org/atlas'
    if phase == 'install':
        page.goto('/items/create')
        expect(page.locator('#appname')).to_be_visible()
        token = page.locator('meta[name="csrf-token"]').get_attribute('content')
        def pin(name, link, color, path):
            icon = ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 24 24">'
                    '<path stroke="white" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" fill="none" d="' + path + '"/></svg>')
            response = page.request.post('/items', multipart={
                '_token': token, 'title': name, 'url': link, 'pinned': '1', 'colour': color,
                'tags[]': '0', 'icon': '', 'file': {'name':'tile.svg','mimeType':'image/svg+xml','buffer':icon.encode()}
            }, max_redirects=0)
            assert response.status in (302, 303), response.status
        pin('Bridge Atlas', target, '#275a89', 'M2 5L9 2L15 5L22 2V19L15 22L9 19L2 22ZM9 2V19M15 5V22')
        for name, color, path in [
            ('Field Notes','#705098','M5 3H20V21H5ZM3 7H7M3 12H7M3 17H7M11 8H16M11 12H16'),
            ('Photo Library','#94495e','M2 4H22V20H2ZM2 17L9 10L15 16L18 13L22 17M16 8H17'),
            ('Radio Room','#146b71','M2 8H22V20H2ZM3 8L18 2M8 11A3 3 0 1 1 7.9 11M15 12H19M15 16H19'),
            ('Reading List','#99572f','M12 6Q8 2 2 4V19Q8 17 12 21Q16 17 22 19V4Q16 2 12 6V21'),
            ('Workshop','#355899','M4 8H20V21H4ZM8 8V4H16V8M4 13H20M12 11V15'),
            ('Calendar','#af4149','M3 5H21V21H3ZM7 2V8M17 2V8M3 11H21M8 16H10'),
            ('Backups','#2c725a','M3 6Q12 0 21 6V18Q12 24 3 18ZM3 6Q12 12 21 6M3 12Q12 18 21 12'),
            ('Weather','#386d91','M7 18Q0 17 4 11Q6 10 7 11C7 1 20 3 18 11Q25 12 20 18ZM10 21L11 20M15 21L16 20'),
            ('Cinema','#86477d','M2 4H22V20H2ZM10 8L16 12L10 16ZM5 4V20M19 4V20'),
            ('Home Lab','#48556a','M2 12L12 3L22 12M5 10V21H19V10M10 21V15H14V21'),
            ('Observatory','#35447f','M4 11L17 4L20 10L7 16ZM12 14L7 22M12 14L17 22M16 2L22 12')]:
            pin(name, 'https://example.org/' + name.lower().replace(' ', '-'), color, path)
    page.goto('/')
    tile = page.locator('section[data-name="Bridge Atlas"]')
    expect(tile).to_be_visible()
    expect(tile.locator('a.link')).to_have_attribute('href', target)
    expect(tile.locator('img.app-icon')).to_have_js_property('complete', True)
    assert tile.locator('img.app-icon').evaluate('(img) => img.naturalWidth > 0')
    page.goto('/items')
    expect(page.locator('td a[href="https://example.org/atlas"]').first).to_be_visible()
    if phase == 'install':
        for n, route in enumerate(['/', '/items', '/settings'], 1):
            page.goto(route)
            page.mouse.move(5, 5)
            page.wait_for_timeout(2400)
            page.screenshot(path=f'shots/{n}.png')
