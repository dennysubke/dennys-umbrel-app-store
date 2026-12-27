"""Register the first account and reopen a saved group after restart."""
import os
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    url = urlsplit(page.url)
    assert url.scheme == 'https'
    base = 'https://' + url.netloc
    email = 'alex@example.org'
    password = os.environ['NAMETAG_TEST_PASSWORD']
    # Wait for the app proxy handoff and Next.js root redirect to finish.
    page.wait_for_url(base + '/login**')
    expect(page.locator('#email')).to_be_visible()
    if phase == 'install':
        expect(page.locator('a[href="/register"]')).to_be_visible()
        response = page.request.post(base + '/api/auth/register',
                                     headers={'Origin': base},
                                     data=dict(email=email, name='Alex', password=password))
        assert response.status == 201, response.status
    assert urlsplit(page.url).netloc == url.netloc
    page.locator('#email').fill(email)
    page.locator('#password').fill(password)
    page.locator('button[type="submit"]').click()
    page.wait_for_url('**/dashboard**')
    group = 'Saturday hiking club'
    if phase == 'install':
        r = page.request.post(base + '/api/groups', headers={'Origin': base},
                              data=dict(name=group, color='#176b70', description='Meet at the trailhead'))
        assert r.status == 201, r.status
        assert r.json()['group']['name'] == group
    page.goto(base + '/groups')
    expect(page.get_by_text(group, exact=True).first).to_be_visible()
