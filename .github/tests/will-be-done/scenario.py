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
        from urllib.parse import urlsplit
        uploads = set()
        def track(req):
            if req.method == 'PUT' and '/api/sync/v4/' in req.url and b'Garden plans' in (req.post_data_buffer or b''):
                uploads.add(urlsplit(req.url).path.split('/chunks/')[0])
        page.on('request', track)
        with page.expect_response(lambda r: r.ok and urlsplit(r.url).path.removesuffix('/commit') in uploads):
            dialog.get_by_role('button', name='Confirm').click()
    page.get_by_text('Garden plans', exact=True).wait_for()
    assert '/spaces' in page.url
