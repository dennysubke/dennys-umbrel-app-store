import os
import re


def verify(page, phase, fixture, version):
    credential = os.environ.pop('APP_TEST_PASS')
    page.locator('input[name=username]').fill('librarian')
    page.locator('input[name=password]').fill(credential)
    if phase == 'install':
        page.locator('input[name=confirmPassword]').fill(credential)
    else:
        assert '/auth/login' in page.url
    page.locator('button[type=submit]').click()
    page.wait_for_url(re.compile(r'/(databases|onboarding|quality-profiles)'))
    assert any(c['name'] == 'session' and c['secure'] and c['httpOnly'] for c in page.context.cookies())
    page.goto('/onboarding')
    page.get_by_role('heading', name='Onboarding', exact=True).wait_for()

    if phase == 'restart':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        origin = page.url.split('/onboarding')[0]
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(origin + '/') else r.abort())
        page.set_viewport_size({'width': 1600, 'height': 900})
        for i, url in enumerate(['/settings/jobs', '/settings/general', '/onboarding'], 1):
            page.goto(url)
            page.wait_for_timeout(1600)
            assert url in page.url
            assert not page.locator('input[type=password]:visible').count()
            page.screenshot(path=path / f'{i:02}.png')
