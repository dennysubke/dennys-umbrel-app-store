import os


def verify(page, phase, fixture, version):
    api = page.context.request
    credential = os.environ.pop('APP_TEST_PASS')
    user = 'librarian'
    assert api.get('/v1/users/me').status == 401
    if phase == 'install':
        created = api.post('/v1/users/create-admin', data={
            'username': user, 'email': 'librarian@example.org', 'password': credential,
        })
        assert created.status == 201
    response = api.post('/v1/users/login', data={'login': user, 'password': credential})
    assert response.ok and response.json()['success']
    identity = api.get('/v1/users/me')
    assert identity.ok and identity.json()['user']['username'] == user
    assert identity.json()['user']['role'] == 'admin'
    page.goto('/')
    page.get_by_text('Plex', exact=False).first.wait_for()
