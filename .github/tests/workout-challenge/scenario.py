def verify(page, phase, fixture, version):
    import os
    from datetime import datetime, timezone
    page.get_by_role('link', name='Create Account').first.wait_for()
    api = page.context.request
    login = dict(email='runner@example.com', password=os.environ.pop('APP_TEST_PASS'))
    if phase == 'install':
        assert api.post('/api/user/', data=dict(**login, first_name='June', last_name='Parker')).status == 201
    response = api.post('/api/token/', data=login)
    assert response.ok
    auth = {'Authorization': 'Bearer ' + response.json()['access']}
    if phase == 'install':
        entry = dict(sport_type='Steps', steps=7216, duration='00:00:00', start_datetime=datetime.now(timezone.utc).isoformat())
        result = api.post('/api/workout/', headers=auth, data=entry)
        assert result.status == 201
        (fixture / 'activity').write_text(str(int(result.json()['id'])))
    path = '/api/workout/' + (fixture / 'activity').read_text() + '/'
    assert api.get(path, headers=auth).json()['steps'] == 7216
