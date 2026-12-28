import os


def verify(page, phase, fixture, version):
    api = page.context.request
    account = {'username': 'editor', 'password': os.environ.pop('APP_TEST_PASS')}
    if phase == 'install':
        assert api.get('/api/auth/authenticated').json()['requiresOnboarding']
        assert api.post('/api/auth/signup', data=account).ok
        assert api.post('/api/auth/onboarding', data={'enableUserAuth': 'true'}).ok
    else:
        assert api.get('/api/auth/authenticated').status == 401
        assert api.post('/api/auth/login', data=account).ok
    assert api.get('/api/auth/authenticated').json()['authType'] == 'Cookie'
    page.goto('/settings/subtitle')
    page.get_by_text('Subtitle', exact=False).first.wait_for(timeout=30000)
    assert '/settings/subtitle' in page.url
