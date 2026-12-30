from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    expect(page.locator('#j_username')).to_be_visible(timeout=60000)
    page.fill('#j_username','admin')
    page.fill('[name=j_password]','admin')
    page.click('input[type=submit]')
    expect(page.locator('#j_username')).to_have_count(0)
    for i, url in enumerate(['/home','/playlists','/personalSettings'],1):
        response = page.goto(url)
        assert response.ok, (i,response.status)
        page.wait_for_timeout(1600)
        page.screenshot(path=f'shots/{i}.png')
