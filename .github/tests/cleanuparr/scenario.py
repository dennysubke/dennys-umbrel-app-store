import os


def verify(page, phase, fixture, version):
    api = page.context.request
    account = {'username': 'librarian', 'password': os.environ.pop('APP_TEST_PASS')}
    if phase == 'install':
        assert api.post('/api/auth/setup/account', data=account).ok
        assert api.post('/api/auth/setup/complete').ok
    state = api.get('/api/auth/status').json()
    assert state['setupCompleted'] and not state['authBypassActive']
    page.goto('/')
    page.locator('input[placeholder="Enter your username"]:visible').fill(account['username'])
    page.locator('input[placeholder="Enter your password"]:visible').fill(account['password'])
    with page.expect_response(lambda r: r.url.endswith('/api/auth/login')) as login:
        page.locator('button[type=submit]').first.click()
    assert login.value.ok
    page.wait_for_url('**/dashboard')
