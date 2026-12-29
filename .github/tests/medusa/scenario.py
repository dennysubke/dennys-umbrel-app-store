from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    page.goto('/addShows/newShow/')
    search = page.locator('.new-show-search input[type=text]').first
    search.fill('The Blue Planet')
    expect(search).to_have_value('The Blue Planet')
