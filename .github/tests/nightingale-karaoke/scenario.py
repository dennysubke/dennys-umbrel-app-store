def verify(page, phase, fixture, version):
    api = page.context.request
    state = api.get('/api/bootstrap').json()
    assert state['dataPathPinned'] and state['libraryPinned']
    assert '/songs' in str(state['config']['library_sources'])
    page.get_by_text('Welcome to Nightingale!', exact=True).wait_for()
    if phase == 'install':
        assert api.post('/api/cmd/create_profile', data={'name': 'Avery'}).ok
    profiles = api.post('/api/cmd/load_profiles', data={}).json()
    assert 'Avery' in profiles['profiles']
    page.goto('/q')
    page.get_by_placeholder('Search songs').wait_for()
    assert page.get_by_text('Queue is empty', exact=True).is_visible()
