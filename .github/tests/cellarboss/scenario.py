import sys


def verify(page, phase, fixture, version):
    password=sys.stdin.readline().strip()
    assert password and version=='0.10.6'
    create=phase=='install'
    page.goto('/login')
    page.locator('#username').fill('admin@example.org')
    page.locator('#password').fill(password)
    with page.expect_response(lambda r:'/api/auth/sign-in/email' in r.url) as login:
        page.locator('button[type=submit]').click()
    assert login.value.ok, login.value.status
    assert any(c['name']=='better-auth.session_token' and c['secure'] and c['httpOnly'] for c in page.context.cookies())
    page.wait_for_url('**/')
    if create:
        page.goto('/locations/new')
        page.get_by_label('Name',exact=True).fill('Stone Cellar')
        page.get_by_role('button',name='Save',exact=True).click()
        page.wait_for_url('**/locations')
    else:
        page.goto('/locations')
    page.get_by_text('Stone Cellar',exact=True).first.wait_for()
