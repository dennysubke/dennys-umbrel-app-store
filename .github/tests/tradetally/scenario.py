def verify(page, phase, fixture, version):
    import os
    api = page.context.request
    origin = page.evaluate('location.origin')
    headers = {'Origin': origin}
    assert api.get('/api/health').ok
    page.goto('/login')
    page.locator('input#password').wait_for()
    credentials = dict(email='robin@example.org', password=os.environ.pop('APP_TEST_PASS'))
    if phase == 'install':
        registration = api.post('/api/auth/register', data=dict(**credentials, username='robinlake'), headers=headers)
        assert registration.ok, registration.status
    login = api.post('/api/auth/login', data=credentials, headers=headers)
    assert login.ok, login.status
    assert login.json()['user']['role'] == 'admin'
    endpoint = '/api/diary/general-notes'
    note = 'Review the afternoon session'
    if phase == 'install':
        headers['X-CSRF-Token'] = next(c['value'] for c in page.context.cookies() if c['name'] == 'csrf_token')
        result = api.post(endpoint, data=dict(title='Session recap', content=note), headers=headers)
        assert result.status == 201, result.status
    response = api.get(endpoint)
    assert response.ok, response.status
    assert any(n['content'] == note for n in response.json()['notes'])
