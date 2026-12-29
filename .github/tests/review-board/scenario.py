import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/account/login/')
    page.fill('#id_username', 'admin')
    page.fill('#id_password', os.environ.pop('INITIAL_LOGIN'))
    page.locator('#login_form button[type=submit]').click()
    page.wait_for_url(lambda url: '/account/login' not in url)
    if phase == 'install':
        origin = page.evaluate('location.origin')
        csrf = next(c['value'] for c in page.context.cookies() if c['name'] == 'csrftoken')
        headers = {'X-CSRFToken': csrf, 'Referer': origin + '/', 'Origin': origin}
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
        page.goto('/dashboard/?view=mine')
        page.wait_for_timeout(1400)
        shoot(2)
        page.goto('/r/new/')
        page.wait_for_timeout(1400)
        shoot(3)
