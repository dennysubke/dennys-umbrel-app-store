import os


def verify(page, phase, fixture, version):
    api = page.request
    assert api.get('/api/health').ok
    body = {'email': 'studio@example.org', 'password': os.environ.pop('APP_TEST_PASS')}
    if phase == 'install':
        created = api.post('/api/auth/signUp', data=dict(body, username='studio', displayName='Studio Team'))
        assert created.ok, created.status
    signed = api.post('/api/auth/signIn', data=body)
    assert signed.ok, signed.status
    account = api.get('/api/users/me').json()
    assert account['isAdmin'] and account['username'] == 'studio'
    security = api.get('/api/configs/admin/security').json()
    assert any(v['name'] == 'secureCookies' and v['allowEdit'] and str(v['value']).lower() == 'true' for v in security)
    page.goto('/upload')
    page.locator('input[type=file]').first.wait_for(state='attached')
