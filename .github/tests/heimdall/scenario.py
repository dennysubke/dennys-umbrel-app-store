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
    page.goto('/')
    tile = page.locator('section[data-name="Bridge Atlas"]')
    expect(tile).to_be_visible()
    expect(tile.locator('a.link')).to_have_attribute('href', target)
    expect(tile.locator('img.app-icon')).to_have_js_property('complete', True)
    assert tile.locator('img.app-icon').evaluate('(img) => img.naturalWidth > 0')
    page.goto('/items')
    expect(page.locator('td a[href="https://example.org/atlas"]').first).to_be_visible()
