import os


def verify(page, phase, fixture, version):
    api = page.context.request
    assert api.get('/getchannels').status in (401, 403)
    logged = api.post('/auth/login', data={
        'username': 'admin', 'password': os.environ.pop('YOUTARR_TEST_PASS'),
    })
    assert logged.ok and logged.json()['username'] == 'admin'
    headers = {'x-access-token': logged.json()['token']}
    assert api.get('/validateToken', headers=headers).ok
    assert api.get('/getchannels', headers=headers).ok
    sessions = api.get('/auth/sessions', headers=headers)
    assert sessions.ok
    records = sessions.json()
    if isinstance(records, dict):
        records = records['sessions']
    assert len(records) >= (2 if phase == 'restart' else 1)
    page.goto('/')
    page.locator('input[type=password]').first.wait_for()
