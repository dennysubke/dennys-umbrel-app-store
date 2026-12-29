from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    page.goto('/index.php/authors')
    expect(page.locator('body')).to_contain_text('Carroll', timeout=30000)
    page.goto('/index.php/books/17/Lewis_Carroll/Alice_s_Adventures_in_Wonderland')
    expect(page.locator('body')).to_contain_text('Wonderland', timeout=30000)
    if phase == 'restart':
        for n, route in enumerate(['/', '/index.php/authors', '/index.php/books/17/Lewis_Carroll/Alice_s_Adventures_in_Wonderland'], 1):
            page.goto(route)
            page.wait_for_timeout(1800)
            page.screenshot(path=f'shots/{n}.png')
