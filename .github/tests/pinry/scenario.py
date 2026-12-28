def verify(page, phase, fixture, version):
    import os
    password = os.environ.pop('APP_TEST_PASS')
    page.get_by_text('Sign up', exact=True).first.wait_for()
    api = page.context.request
    base = page.evaluate('location.origin')
    def post(path, payload, expected):
        csrf = next(c['value'] for c in page.context.cookies() if c['name'] == 'csrftoken')
        result = api.post('/api/v2/'+path+'/', data=payload, headers={'X-CSRFToken':csrf, 'Origin':base,'Referer':base+'/'})
        assert result.status == expected, (path, result.status)
    creds = dict(username='studio', password=password)
    api.get('/api/v2/profile/users/')
    if phase == 'install':
        post('profile/users', dict(**creds, email='studio@example.org', password_repeat=password),201)
    post('profile/login', creds, 200)
    if phase == 'install':
        post('boards', {'name':'Pattern Library','private':True},201)
    page.goto('/boards/users/studio')
    page.get_by_text('Pattern Library',exact=True).first.wait_for()
