def verify(page, phase, fixture, version):
    import os
    from urllib.parse import urlsplit
    setup = phase == 'install'
    page.wait_for_url('**/setup' if setup else '**/login*')
    page.locator('input[name=username]').fill('screenclub')
    page.locator('input[name=password]').fill(os.environ.pop('APP_TEST_PASS'))
    with page.expect_response(lambda r: r.request.method=='POST' and urlsplit(r.url).path.rstrip('/') == ('/api/setup/create_admin' if setup else '/api/auth')) as response:
        page.locator('button[type=submit]').first.click()
    assert response.value.ok
    page.wait_for_url(lambda url: urlsplit(url).path == '/')
    assert page.evaluate('Boolean(localStorage.getItem("token"))')
