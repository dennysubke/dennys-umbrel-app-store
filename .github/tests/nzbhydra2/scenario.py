import re
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width': 1440, 'height': 704})
    expect(page.locator('body')).to_contain_text('Search', timeout=60000)
    if phase == 'install':
        page.get_by_role('button', name='Close', exact=True).last.click(timeout=20000)
    else:
        expect(page.get_by_text('Welcome to NZBHydra 2')).to_have_count(0)
    page.get_by_text('Config', exact=True).first.click()
    page.get_by_text('Categories', exact=True).first.click()
    expect(page.locator('body')).to_contain_text('Categories')
    page.get_by_text('Indexers', exact=True).first.click()
    page.wait_for_timeout(1800)
    print('Config controls', page.locator('button').all_text_contents()[:18])
    page.locator('[data-testid=config-indexer-add]').or_(page.get_by_text(re.compile('^Add (new )?indexer$', re.I))).first.click()
    expect(page.locator('body')).to_contain_text(re.compile('Add indexer|Newznab', re.I))
    if phase == 'restart':
        page.wait_for_timeout(900)
        page.screenshot(path='shots/2.png')
        page.keyboard.press('Escape')
        page.get_by_text('Categories', exact=True).first.click()
        page.wait_for_timeout(2200)
        page.screenshot(path='shots/3.png')
        page.goto('/')
        page.wait_for_timeout(2000)
        page.locator('input[type=text]:visible, input[type=search]:visible').first.fill('Northern lights')
        page.screenshot(path='shots/1.png')
