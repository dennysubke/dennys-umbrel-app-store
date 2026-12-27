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
    page.wait_for_function("typeof jwt === 'string' && jwt.length > 0")
    title = 'Garden party'
    if phase == 'install':
        status = page.evaluate("""async title => {
          const r = await fetch('/api/auth/wishlists', {
            method:'POST', headers:{'Content-Type':'application/json', Authorization:jwt},
            body:JSON.stringify({name:title, description:'Picnic equipment',
              claimable:true, expires:false, public:false, hide_claimers:true,groups:[]})});
          return r.status;
        }""", title)
        assert status == 201, status
        page.reload()
    expect(page.locator('.wishlist-title').filter(has_text=title)).to_be_visible()
