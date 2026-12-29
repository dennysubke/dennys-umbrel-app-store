from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    page.goto('/addShows/newShow/')
    expect(page.locator('.new-show-search input[type=text]').first).to_be_visible(timeout=30000)
    page.goto('/config/subtitles/')
    expect(page.locator('h3').filter(has_text='Subtitles Search').first).to_be_visible(timeout=30000)
    page.goto('/config/search/')
    expect(page.get_by_text('General Search Settings', exact=True).first).to_be_visible(timeout=30000)
    page.goto('/config/postProcessing/')
    page.get_by_text('Episode Naming', exact=True).first.click()
    expect(page.locator('h3').filter(has_text='Episode Naming').first).to_be_visible()
