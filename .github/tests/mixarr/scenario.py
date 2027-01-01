import sys, hashlib, hmac
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    owner=sys.stdin.readline().strip()
    assert owner and version=='3.0.3'
    password=hmac.new(owner.encode(), b'isolated profile',hashlib.sha256).hexdigest()[:20]+'Q1!'
    fresh=phase!='restart'
    if fresh:
        page.goto('/setup',wait_until='domcontentloaded')
        page.get_by_role('button',name='Get Started').click()
        page.get_by_placeholder('admin',exact=True).fill('listener')
        page.get_by_placeholder('Administrator',exact=True).fill('Cedar Radio')
        page.get_by_placeholder('Minimum 8 characters').fill(password)
        page.get_by_placeholder('Repeat password').fill(password)
        page.locator('button[type=submit]').click()
        page.locator('input[type=url]').wait_for()
        page.locator('button[type=submit]').click()
        page.get_by_role('button',name='Continue to Connections').click()
        page.wait_for_url('**/connections')
    else:
        page.goto('/login?returnTo=/connections',wait_until='domcontentloaded')
        page.get_by_placeholder('Enter your username').fill('listener')
        page.get_by_placeholder('Enter your password').fill(password)
        page.locator('button[type=submit]').click()
        page.wait_for_url('**/connections')
    page.get_by_role('button',name='Add connection').first.wait_for()
    page.goto('/subscriptions',wait_until='domcontentloaded')
    page.get_by_role('button',name='New Subscription').click()
    dialog=page.get_by_role('dialog')
    dialog.get_by_text('Global Top 50 Artists',exact=True).click()
    dialog.get_by_role('button',name='Save',exact=True).wait_for()
    dialog.get_by_role('button',name='Cancel',exact=True).click()
    page.goto('/users/me',wait_until='domcontentloaded')
    edit=page.get_by_role('button',name='Edit Profile')
    edit.wait_for()
    if fresh:
        edit.click()
        dialog.get_by_placeholder('Your display name').fill('Evening Radio')
        with page.expect_response(lambda r:r.url.endswith('/api/auth/profile') and r.request.method=='PUT') as saved:
            dialog.get_by_role('button',name='Save Changes').click()
        assert saved.value.ok
        dialog.wait_for(state='hidden')
    result=page.request.get('/api/auth/profile')
    assert result.ok and result.json()['user']['displayName']=='Evening Radio'
