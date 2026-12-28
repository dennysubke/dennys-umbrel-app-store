def verify(page, phase, fixture, version):
    import os, re
    first = phase == 'install'
    password = os.environ.pop('APP_TEST_PASS')
    page.goto('/register' if first else '/login')
    page.get_by_role('textbox', name='Email').fill('admin@example.org')
    page.locator('input[type=password]').first.fill(password)
    if first:
        page.locator('input[type=password]').nth(1).fill(password)
        page.get_by_role('button', name='Create').click()
        page.get_by_text('Name your workspace').wait_for()
        page.get_by_role('button', name='Continue').click()
        page.get_by_role('link', name='Skip setup').click()
    else:
        page.get_by_role('button', name='Login').click()
    page.wait_for_url('**/monitors')
    if first:
        page.get_by_test_id('create-entity').click()
        page.locator('input[name=name]').fill('Local service check')
        page.locator('input[name=url]').fill('http://127.0.0.1:8383/api/v1/health')
        page.get_by_role('button', name='Create', exact=True).click()
        page.wait_for_url(re.compile(r'/monitors/(?!new$)[a-zA-Z0-9-]+$'))
    page.goto('/monitors')
    page.get_by_text('Local service check', exact=True).first.wait_for()
    assert page.context.request.get('/api/v1/health').ok
