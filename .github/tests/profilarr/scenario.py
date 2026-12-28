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
