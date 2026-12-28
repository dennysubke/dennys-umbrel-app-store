import base64
import os
import secrets


def verify(page, phase, fixture, version):
    page.goto('/dashboard')
    page.fill('#inputUsername', 'admin')
    page.fill('#inputPassword', os.environ.pop('DAV_ADMIN'))
    page.press('#inputPassword', 'Enter')
    page.wait_for_url('**/dashboard')
    key = fixture / 'dav-test'
    if phase == 'install':
        key.write_text(secrets.token_hex(18))
        page.goto('/users/new')
        for field, value in [('username', 'studio'), ('displayName', 'Studio North'), ('email', 'studio@example.org'), ('password_first', key.read_text()), ('password_second', key.read_text())]:
            page.fill('#user_' + field, value)
        page.click('#user_save')
        page.wait_for_url('**/users/')
    page.goto('/users/')
    page.locator('a[href="mailto:studio@example.org"]').first.wait_for()
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size(dict(width=1440, height=720))
        for n, url in enumerate(['/dashboard', '/users/', '/calendars/1'], 1):
            assert page.goto(url).ok
            page.locator('h1').wait_for()
            page.wait_for_timeout(450)
            page.screenshot(path=path / f'{n}.png')
        page.goto('/users/')
    api = page.context.browser.new_context(base_url=page.url.split('/users/')[0]).request
    endpoint = '/dav/calendars/studio/default/'
    challenge = api.fetch(endpoint, method='PROPFIND', headers={'Depth': '0'}, max_redirects=0)
    assert challenge.status == 401, challenge.status
    auth = base64.b64encode(('studio:' + key.read_text()).encode()).decode()
    response = api.fetch(endpoint, method='PROPFIND', headers={'Depth': '0', 'Authorization': 'Basic ' + auth})
    assert response.status == 207 and 'multistatus' in response.text()
