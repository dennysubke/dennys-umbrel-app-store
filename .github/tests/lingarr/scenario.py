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

    if phase == 'restart':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        origin = page.url.split('/settings/')[0]
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(origin + '/') else r.abort())
        page.set_viewport_size({'width': 1230, 'height': 588})
        for i, url in enumerate(['/settings/services', '/settings/subtitle', '/settings/automation', '/settings/tasks'], 1):
            page.goto(url)
            page.wait_for_timeout(1600)
            assert url in page.url
            assert not page.locator('input[type=password]:visible').count()
            page.screenshot(path=path / f'{i:02}.png')
