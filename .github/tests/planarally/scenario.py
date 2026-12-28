def verify(page, phase, fixture, version):
    import os
    from urllib.parse import urljoin, urlsplit
    setup = phase == 'install'
    if setup:
        page.get_by_role('button', name='Register', exact=True).click()
    page.locator('#username').fill('cartographer')
    page.locator('#password').fill(os.environ.pop('APP_TEST_PASS'))
    path = '/api/register' if setup else '/api/login'
    with page.expect_response(lambda r: urlsplit(r.url).path == path and r.request.method == 'POST') as result:
        page.locator('button[type=submit]:visible').click()
    assert result.value.ok, result.value.status
    page.locator('#dm .sessions').wait_for(state='attached')
    client = page.context.request
    url = urljoin(page.url, '/api/rooms')
    if setup:
        created = client.post(url, data={'name':'Copper Keep','logo':-1})
        assert created.ok, created.status
    assert any(room['name'] == 'Copper Keep' for room in client.get(url).json()['owned'])
    page.goto(urljoin(page.url, '/dashboard/games/list'))
    page.get_by_text('Copper Keep', exact=True).first.wait_for()
