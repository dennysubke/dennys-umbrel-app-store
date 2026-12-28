import os
import time


def verify(page, phase, fixture, version):
    api = page.context.request
    user = {'username': 'archivist', 'password': os.environ.pop('APP_TEST_PASS')}
    if phase == 'install':
        assert api.get('/api/auth/verify').json()['initialUser']
        client = {'client': 'Transmission', 'type': 'rpc', 'version': 1,
                  'url': 'http://library:9091/transmission/rpc',
                  'username': 'librarian', 'password': os.environ.pop('LIBRARY_PASS')}
        assert api.post('/api/auth/register', data={**user, 'level': 10, 'client': client}).ok
    else:
        assert api.get('/api/auth/verify').status == 401
        assert api.post('/api/auth/authenticate', data=user).ok
    identity = api.get('/api/auth/verify').json()
    assert identity['username'] == user['username'] and identity['level'] == 10
    for _ in range(20):
        if api.get('/api/client/connection-test').ok:
            break
        time.sleep(2)
    else:
        raise AssertionError('Transmission connection failed')
    assert api.get('/api/client/settings').ok
    page.goto('/')
    page.locator('[aria-label=Settings]').click()
    page.get_by_text('User Interface', exact=True).first.wait_for()
