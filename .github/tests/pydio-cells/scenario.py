import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    page.locator('#application-login').fill('admin', timeout=90000)
    page.locator('#application-password').fill(os.environ.pop('INITIAL_LOGIN'))
    page.locator('#application-password').press('Enter')
    personal = page.get_by_text('Personal Files', exact=True).first
    expect(page.locator('#application-password')).to_have_count(0, timeout=60000)
    expect(page.locator('body')).to_contain_text('All Files', timeout=90000)
    page.wait_for_timeout(3500)
    skip = page.get_by_role('button', name='Skip', exact=False).first
    if skip.is_visible():
        skip.click()
    else:
        page.keyboard.press('Escape')
    page.wait_for_timeout(900)
    if not personal.is_visible():
        page.get_by_text('All Files', exact=True).first.click()
    personal.click(timeout=30000)
    page.wait_for_timeout(3000)
    tour = page.get_by_text('Skip', exact=True).last
    if tour.is_visible():
        tour.click()
        page.wait_for_timeout(1200)
        page.keyboard.press('Escape')
        page.mouse.click(634, 484)
    if phase == 'install':
        for name in ['Fieldwork', 'Project briefs', 'Research photos']:
            page.evaluate("window.pydio.getController().fireAction('mkdir')")
            entry = page.locator('input[type=text]:visible').last
            entry.fill(name)
            entry.press('Enter')
            expect(page.locator('body')).to_contain_text(name, timeout=30000)
    expect(page.locator('body')).to_contain_text('Research photos', timeout=30000)
    if phase == 'restart':
        page.wait_for_timeout(1700)
        page.screenshot(path='shots/1.png')
        page.evaluate("window.pydio.getController().fireAction('mkdir')")
        page.locator('input[type=text]:visible').last.fill('Expedition notes')
        page.wait_for_timeout(700)
        page.screenshot(path='shots/2.png')
        page.keyboard.press('Enter')
        page.wait_for_timeout(1000)
        page.get_by_role('button', name='New', exact=False).last.click()
        page.wait_for_timeout(1400)
        page.screenshot(path='shots/3.png')
