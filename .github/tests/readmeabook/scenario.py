def verify(page, phase, fixture, version):
    api = page.context.request
    health = api.get('/api/health')
    assert health.ok and health.json()['database'] == 'connected'
    setup = api.get('/api/setup/status')
    assert setup.ok and setup.json()['setupComplete'] is False
    page.goto('/setup', wait_until='domcontentloaded')
    page.get_by_text('Welcome to ReadMeABook!', exact=True).wait_for()
    page.get_by_role('button', name='Get Started').click()
    page.get_by_text('Audiobookshelf', exact=True).first.wait_for()
    page.get_by_text('Audiobookshelf', exact=True).first.click()
