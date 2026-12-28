def verify(page, phase, fixture, version):
    import os, re
    from urllib.parse import urlsplit
    setup = phase == 'install'
    connections = []
    page.on('websocket', lambda socket: connections.append(urlsplit(socket.url)))
    page.goto('/signup' if setup else '/signin')
    page.get_by_label('Email address').fill('robin@example.org')
    if setup:
        page.get_by_label('Name', exact=True).fill('Robin Lake')
    page.locator('input#password').fill(os.environ.pop('APP_TEST_PASS'))
    page.get_by_role('button', name=re.compile('sign up' if setup else 'sign in', re.I)).click()
    page.wait_for_url('**/dashboard**')
    name = 'Sabbatical savings'
    if setup:
        page.get_by_role('button', name="OK, let's go!").click()
        page.get_by_role('button', name='Create', exact=True).click()
        dialog = page.get_by_role('dialog')
        dialog.get_by_label('Name').fill(name)
        dialog.get_by_role('button', name=re.compile('create|save', re.I)).click()
    page.get_by_text(name, exact=True).filter(visible=True).first.wait_for()
    assert any(url.scheme == 'wss' and url.netloc == urlsplit(page.url).netloc and url.path.endswith('/sync') for url in connections)
