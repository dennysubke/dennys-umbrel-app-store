import os
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.fill('#password', os.environ.pop('CHHOTO_TEST_PASS'))
    page.click('#password-login-button')
    page.wait_for_selector('#login-dialog', state='hidden')
    alias = 'fieldguide'
    target = 'https://example.org/field-guide'
    if phase == 'install':
        page.fill('#longUrl', target)
        page.fill('#shortUrl', alias)
        page.click('#controls button')
    row = page.locator('#url-table tr').filter(has_text=alias).first
    expect(row).to_be_visible(timeout=15000)
    row.get_by_title('Show Short URL Info', exact=True).click()
    expect(page.locator('#info-long')).to_have_text(target)
    response = page.request.get('/' + alias, max_redirects=0)
    assert response.status in (302, 307) and response.headers['location'] == target
    client = page.context.browser.new_context()
    try:
        redirect = client.request.get('https://' + urlsplit(page.url).netloc + '/' + alias, max_redirects=0)
        assert '/app-auth' in redirect.headers['location']
    finally:
        client.close()
