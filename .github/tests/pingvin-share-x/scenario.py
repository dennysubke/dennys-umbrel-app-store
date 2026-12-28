import os


def verify(page, phase, fixture, version):
    api = page.request
    assert api.get('/api/health').ok
    body = {'email': 'studio@example.org', 'password': os.environ.pop('APP_TEST_PASS')}
    if phase == 'install':
        created = api.post('/api/auth/signUp', data=dict(body, username='studio', displayName='Studio Team'))
        assert created.ok, created.status
    signed = api.post('/api/auth/signIn', data=body)
    assert signed.ok, signed.status
    account = api.get('/api/users/me').json()
    assert account['isAdmin'] and account['username'] == 'studio'
    security = api.get('/api/configs/admin/security').json()
    assert any(v['name'] == 'secureCookies' and v['allowEdit'] and str(v['value']).lower() == 'true' for v in security)
    page.goto('/upload')
    page.locator('input[type=file]').first.wait_for(state='attached')

    if phase == 'restart':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        origin = page.evaluate('location.origin')
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin + '/') else r.abort())
        page.set_viewport_size({'width': 1350,'height':660})
        def shot(number):
            page.wait_for_timeout(1600)
            page.screenshot(path=path / (str(number)+'.png'))
        shot(1)
        page.locator('input[type=file]:not([webkitdirectory])').first.set_input_files([
            {'name':'Location notes.txt','mimeType':'text/plain','buffer':b'North Beach at 6 PM'},
            {'name':'Lighting plan.md','mimeType':'text/markdown','buffer':b'# Golden hour'},
            {'name':'Call sheet.csv','mimeType':'text/csv','buffer':b'Time,Location\n18:00,Beach'}])
        shot(2)
        page.keyboard.press('Escape')
        shot(3)
        for n, route in enumerate(['/admin/config/security','/account/reverseShares','/admin/config/share'],4):
            page.goto(route)
            shot(n)
            if n==5:
                page.get_by_role('button',name='Create',exact=True).first.click()
                shot(7)
