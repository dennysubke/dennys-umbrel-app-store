import os
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    def login(user, password):
        page.goto('/account/login/')
        page.fill('#id_username', user)
        page.fill('#id_password', password)
        page.locator('#login_form button[type=submit]').click()
        page.wait_for_url(lambda url: '/account/login' not in url)
        origin = page.evaluate('location.origin')
        csrf = next(c['value'] for c in page.context.cookies() if c['name'] == 'csrftoken')
        return {'X-CSRFToken': csrf, 'Referer': origin + '/', 'Origin': origin}

    key = fixture / '.reviewer'
    if phase == 'install':
        headers = login('admin', os.environ.pop('INITIAL_LOGIN'))
        with os.fdopen(os.open(key, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as stream:
            stream.write(secrets.token_urlsafe(27))
        user = page.request.post('/api/users/', headers=headers, form={
            'username': 'ellis', 'first_name': 'Ellis', 'last_name': 'River',
            'email': 'ellis@example.invalid', 'password': key.read_text()})
        assert user.status == 201, user.status
        page.context.clear_cookies(name='rbsessionid')
    headers = login('ellis', key.read_text())
    if phase == 'install':
        for title, description, testing in [
            ('Improve keyboard navigation', 'Move focus to the selected tab and restore it when the dialog closes.',
             'Checked the tab order in the settings dialog and the command palette.'),
            ('Add compact project cards', 'Fit small screens without hiding project owners.', 'Checked mobile widths.'),
            ('Update the search toolbar', 'Keep active filters in view.', 'Tested combined filters.'),
        ]:
            result = page.request.post('/api/review-requests/', headers=headers, form={})
            assert result.status == 201, result.status
            number = result.json()['review_request']['id']
            draft = page.request.put(f'/api/review-requests/{number}/draft/', headers=headers,
                                     form={'summary': title, 'description': description, 'testing_done': testing})
            assert draft.ok, draft.status
    page.goto('/r/1/')
    expect(page.locator('body')).to_contain_text('Improve keyboard navigation')
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1330, 'height': 637})

        def shoot(n):
            page.mouse.move(0, 0)
            page.wait_for_timeout(850)
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        shoot(1)
        for title in ['Align navigation icons', 'Use consistent form labels', 'Simplify the filters',
                      'Keep focus after a search', 'Add a clear button', 'Adjust the tablet layout']:
            request = page.request.post('/api/review-requests/', headers=headers, form={})
            number = request.json()['review_request']['id']
            result = page.request.put(f'/api/review-requests/{number}/draft/', headers=headers,
                                      form={'summary': title})
            assert result.ok
        page.goto('/dashboard/?view=mine')
        page.wait_for_timeout(1400)
        shoot(2)
        page.goto('/account/preferences/')
        page.get_by_text('Settings', exact=True).filter(visible=True).first.click()
        expect(page.get_by_text('Enable syntax highlighting', exact=False).first).to_be_visible()
        page.wait_for_timeout(1400)
        shoot(3)
