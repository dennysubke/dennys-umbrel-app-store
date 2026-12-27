"""Verify seeded owner login and a private list before and after restart."""
import os
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    url = urlsplit(page.url)
    assert url.scheme == 'https'
    base = 'https://' + url.netloc
    page.goto(base + '/login?next=/wishlists')
    page.locator('#email').fill('admin@example.invalid')
    page.locator('#password').fill(os.environ['INITIAL_PASSWORD'] + 'Aa7')
    page.locator('#log-in-button').click()
    page.wait_for_url('**/wishlists')
    title = 'Garden party'
    row = page.locator('.wishlist-title').filter(has_text=title)
    if phase == 'install':
        page.get_by_role('button', name='Create wishlist', exact=True).click()
        modal = page.locator('#myModal')
        modal.locator('#wishlist_name').fill(title)
        modal.locator('#wishlist_description').fill('Picnic equipment')
        advance = modal.get_by_role('button', name='Next', exact=True)
        advance.click()
        modal.locator('#wishlist_expires').uncheck()
        advance.click()
        expect(modal.locator('#wishlist_public')).not_to_be_checked()
        with page.expect_response('**/api/auth/groups') as groups:
            advance.click()
        assert groups.value.ok
        with page.expect_response(lambda r: '/api/auth/wishlists' in r.url and r.request.method == 'POST') as created:
            modal.get_by_role('button', name='Create wishlist', exact=True).click()
        assert created.value.status == 201
        expect(row).to_be_visible()
        page.reload()
    expect(row).to_be_visible()
