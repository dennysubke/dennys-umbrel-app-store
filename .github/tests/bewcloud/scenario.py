"""Verify first signup, account and directory persistence in a fresh browser."""
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    import os
    secret = os.environ.pop('BEW_TEST_PASS')
    email = 'reader@example.org'
    if phase == 'install':
        page.goto('/signup')
        page.locator('input[name=email]').fill(email)
        page.locator('input[name=password]').fill(secret)
        page.locator('form button[type=submit]').click()
        page.wait_for_url('**/login?success=signup*')
    page.goto('/login')
    page.locator('input[name=email]').fill(email)
    page.locator('input[name=password]').fill(secret)
    page.locator('form button[type=submit]').click()
    expect(page.get_by_text('Dashboard', exact=True).filter(visible=True).first).to_be_visible()
    headers = {'Origin': page.evaluate('location.origin')}
    if phase == 'install':
        r = page.request.post('/api/files/create-directory', headers=headers,
                              data={'parentPath': '/', 'name': 'Fieldwork'})
        assert r.ok and r.json()['success']
    r = page.request.post('/api/files/get-directories', headers=headers, data={'parentPath': '/'})
    assert r.ok and any(d['directory_name'] == 'Fieldwork' for d in r.json()['directories'])
    page.goto('/files')
    expect(page.get_by_text('Fieldwork', exact=True).filter(visible=True).first).to_be_visible()
