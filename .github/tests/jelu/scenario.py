def verify(page, phase, fixture, version):
    import os
    from urllib.parse import urljoin
    setup = phase == 'install'
    password = os.environ.pop('APP_TEST_PASS')
    names = page.locator('input[type=text]:visible')
    passwords = page.locator('input[type=password]:visible')
    for i in range(2 if setup else 1):
        names.nth(i).fill('bookclub')
        passwords.nth(i).fill(password)
    passwords.last.press('Enter')
    passwords.first.wait_for(state='hidden')
    endpoint = urljoin(page.url, '/api/v1/books')
    title = 'The Secret Garden'
    client = page.context.request
    if setup:
        created = client.post(endpoint, data={'title': title, 'language': 'en'})
        assert created.ok, created.status
        assert created.json()['title'] == title
    result = client.get(endpoint)
    assert result.ok, result.status
    assert any(book['title'] == title for book in result.json()['content'])
