"""Create the administrator, then sign back in after a full restart."""
import os
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    origin = 'https://' + urlsplit(page.url).netloc
    page.wait_for_url(origin + '/login**')
    password = os.environ['PORTFOLIO_TEST_PASSWORD']
    if phase == 'install':
        page.goto(origin + '/register')
        page.locator('#name').fill('Alex Morgan')
        page.locator('#password_confirmation').fill(password)
    form = page.locator('form').filter(has=page.locator('#email'))
    assert urlsplit(form.get_attribute('action')).netloc == urlsplit(origin).netloc
    form.locator('#email').fill('alex@example.org')
    form.locator('#password').fill(password)
    form.locator('button[type="submit"]').click()
    page.wait_for_url(origin + '/dashboard**')
    expect(page.get_by_text('Dashboard', exact=True).first).to_be_visible()
    assert page.request.get(origin + '/portfolio/create', max_redirects=0).status == 200
