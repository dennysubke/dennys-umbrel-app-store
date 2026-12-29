import re
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width': 1440, 'height': 704})
    expect(page.locator('body')).to_contain_text('Search', timeout=60000)
    if phase == 'install':
        page.get_by_role('button', name='Close', exact=True).last.click(timeout=20000)
    else:
        expect(page.get_by_text('Welcome to NZBHydra 2')).to_have_count(0)
    nav = page.locator('a[href$="/config/main"]:visible').first
    expect(nav).to_be_visible()
    nav.click()
    page.locator('a[href$="/config/categories"]:visible').first.click()
    expect(page.get_by_test_id('config-tab-body')).to_be_visible()
    page.locator('a[href$="/config/indexers"]:visible').first.click()
    expect(page.get_by_test_id('config-indexer-add')).to_be_visible()
    page.get_by_test_id('config-indexer-add').click()
    expect(page.get_by_role('dialog')).to_contain_text(re.compile('Add indexer', re.I))
    if phase == 'restart':
        page.wait_for_timeout(900)
        page.screenshot(path='shots/2.png')
        page.keyboard.press('Escape')
        page.locator('a[href$="/config/categories"]:visible').first.click()
        page.wait_for_timeout(2200)
        page.screenshot(path='shots/3.png')
        page.goto('/')
        page.wait_for_timeout(2000)
        page.locator('input[type=text]:visible, input[type=search]:visible').first.fill('Northern lights')
        page.screenshot(path='shots/1.png')
