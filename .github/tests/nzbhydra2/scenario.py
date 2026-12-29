import re
from playwright.sync_api import expect


def dismiss(page):
    page.wait_for_timeout(1600)
    for _ in range(5):
        dialog = page.get_by_role('dialog').last
        if not dialog.is_visible():
            break
        close = dialog.get_by_role('button', name=re.compile('^(Close|OK|Dismiss)$', re.I))
        if close.count():
            close.last.click()
        else:
            page.keyboard.press('Escape')
        page.wait_for_timeout(550)


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width': 1440, 'height': 704})
    expect(page.locator('body')).to_contain_text('Search', timeout=60000)
    # New browser contexts have independent first-visit announcements.
    dismiss(page)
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
        dismiss(page)
        page.locator('input[type=text]:visible, input[type=search]:visible').first.fill('Northern lights')
        page.screenshot(path='shots/1.png')
