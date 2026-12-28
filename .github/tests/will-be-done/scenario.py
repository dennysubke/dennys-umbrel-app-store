def verify(page, phase, fixture, version):
    import os
    password = os.environ.pop('APP_TEST_PASS')
    first = phase == 'install'
    page.goto('/signup' if first else '/login')
    page.get_by_label('Email address').fill('planner@example.org')
    page.get_by_label('Password', exact=True).fill(password)
    if first:
        page.get_by_label('Confirm password').fill(password)
    page.get_by_role('button', name='Create account' if first else 'Sign in', exact=True).click()
    page.get_by_role('heading', name='Your Spaces').wait_for()
    if first:
        page.get_by_role('button', name='Create your first space').or_(page.get_by_role('button', name='New Space')).first.click()
        dialog = page.get_by_role('dialog', name='Enter space name:')
        dialog.get_by_role('textbox').fill('Garden plans')
        dialog.get_by_role('button', name='Confirm').click()
    page.get_by_text('Garden plans', exact=True).wait_for()
    assert '/spaces' in page.url
