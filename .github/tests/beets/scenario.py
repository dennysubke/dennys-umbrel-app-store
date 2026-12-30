from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1080,'height':528})
    page.goto('/')
    query = page.locator('#query')
    query.fill('artist:Studio')
    query.press('Enter')
    results = page.locator('#results li')
    expect(results).to_have_count(12, timeout=30000)
    results.first.click()
    expect(page.locator('#extra-detail')).to_contain_text('FLAC')
    page.locator('#main-detail .play').click()
    page.wait_for_function("document.querySelector('audio').currentTime > 0")
