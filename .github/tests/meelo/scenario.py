import os


def verify(page, phase, fixture, version):
    page.locator('input[type=password]').first.wait_for(timeout=60000)
    api = page.context.request
    password = os.environ.pop('APP_TEST_PASS')
    if phase == 'install':
        assert api.post('/api/users', data={'name': 'listener', 'password': password}).ok
    response = api.post('/api/auth/login', data={'username': 'listener', 'password': password})
    assert response.ok
    auth = {'Authorization': 'Bearer ' + response.json()['access_token']}
    assert api.get('/api/users/me', headers=auth).ok
    if phase == 'install':
        assert api.post('/api/libraries', data={'name': 'Music', 'path': 'Music'}, headers=auth).ok
    result = api.get('/api/libraries/music', headers=auth)
    assert result.ok and result.json()['name'] == 'Music'
    assert api.get('/scanner/').ok
