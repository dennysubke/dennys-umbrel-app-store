def verify(page, phase, fixture, version):
    import os
    password = os.environ.pop('JETLOG_TEST_PASS')
    page.wait_for_url('**/login')
    page.locator('input[name=username]').fill('admin')
    page.locator('input[name=password]').fill(password)
    with page.expect_response(lambda r:r.url.endswith('/api/auth/token')) as result:
        page.get_by_role('button', name='Sign in').click()
    assert result.value.ok
    auth = {'Authorization': 'Bearer ' + result.value.json()['access_token']}
    api = page.context.request
    if phase == 'install':
        entry = dict(username='admin', date='2026-04-12', origin='EDDB', destination='EHAM')
        assert api.post('/api/flights', headers=auth, data=entry).status == 201
    flights = api.get('/api/flights', headers=auth).json()
    assert len(flights) == 1 and flights[0]['destination']['icao'] == 'EHAM'
