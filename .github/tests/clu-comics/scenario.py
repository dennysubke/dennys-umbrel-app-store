def verify(page, phase, fixture, version):
    import os
    from urllib.parse import urljoin, urlsplit
    origin = urlsplit(page.url).netloc
    page.route('**/*', lambda route: route.continue_() if urlsplit(route.request.url).netloc == origin else route.abort())
    page.locator('#username').fill('owner')
    page.locator('#password').fill(os.environ.pop('CLU_TEST_PASS'))
    with page.expect_response(lambda r: r.request.method == 'POST' and urlsplit(r.url).path == '/login') as login:
        page.locator('button[type=submit]').click()
    assert login.value.status in (302, 303)
    endpoint = urljoin(page.url, '/api/setup/state')
    api = page.context.request
    if phase == 'install':
        saved = api.post(endpoint, data={'state':'skipped','last_step':'library'})
        assert saved.ok and saved.json()['success']
    state = api.get(endpoint).json()
    assert state['state'] == 'skipped' and state['last_step'] == 'library'
