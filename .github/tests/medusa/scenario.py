from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    page.goto('/addShows/newShow/')
    search = page.locator('.new-show-search input[type=text]').first
    search.fill('The Blue Planet')
    expect(search).to_have_value('The Blue Planet')
    if phase == 'restart':
        page.wait_for_timeout(1600)
        page.screenshot(path='shots/1.png')
    page.goto('/config/search/')
    expect(page.get_by_text('General Search Settings', exact=True).first).to_be_visible(timeout=30000)
    if phase == 'restart':
        page.wait_for_timeout(1300)
        page.screenshot(path='shots/2.png')
    page.goto('/config/postProcessing/')
    page.get_by_text('Episode Naming', exact=True).first.click()
    expect(page.locator('h3').filter(has_text='Episode Naming').first).to_be_visible()
    if phase == 'restart':
        page.wait_for_timeout(2200)
        page.screenshot(path='shots/3.png')
