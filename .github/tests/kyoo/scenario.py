import os
import time


def verify(page, phase, fixture, version):
    api = page.context.request
    for _ in range(60):
        if api.get('/auth/ready').ok and api.get('/').ok:
            break
        time.sleep(2)
    else:
        raise AssertionError('Kyoo not ready')
    page.reload(wait_until='domcontentloaded')
    page.wait_for_function('document.body.innerText.trim().length > 12')
    assert api.get('/api/ready').status == 401
    password = os.environ.pop('APP_TEST_PASS')
    if phase == 'install':
        assert api.post('/auth/users', data={'username': 'viewer', 'email': 'viewer@example.org', 'password': password}).ok
    response = api.post('/auth/sessions', data={'login': 'viewer', 'password': password})
    assert response.ok
    auth = {'Authorization': 'Bearer ' + response.json()['token']}
    profile = api.get('/auth/users/me', headers=auth)
    assert profile.ok and profile.json()['username'] == 'viewer'
    for path in ['/api/ready', '/video/ready', '/scanner/ready']:
        for _ in range(45):
            if api.get(path, headers=auth).ok:
                break
            time.sleep(2)
        else:
            raise AssertionError('Service not ready: ' + path)
