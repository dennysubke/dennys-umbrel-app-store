import os


def verify(page, phase, fixture, version):
    page.locator('#username').fill('admin')
    page.locator('#password').fill(os.environ.pop('ABR_TEST_PASS'))
    with page.expect_response(lambda r: r.url.endswith('/auth/login/hx-login')) as login:
        page.locator('#submit').click()
    assert login.value.ok
    page.locator('#password').wait_for(state='detached')
    api = page.context.request
    if phase == 'install':
        response = api.post('/search/manual/hx-add', form={'title': 'The Secret Garden', 'author': 'Frances Hodgson Burnett'})
        assert response.ok
    page.goto('/wishlist/manual')
    page.get_by_text('The Secret Garden', exact=False).first.wait_for()
    if phase == 'restart':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        origin = page.url.split('/wishlist/')[0]
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(origin + '/') else r.abort())
        page.set_viewport_size({'width': 1230, 'height': 588})
        for title, author in [('Persuasion', 'Jane Austen'), ('The Time Machine', 'H. G. Wells'), ('The Lost World', 'Arthur Conan Doyle')]:
            assert api.post('/search/manual/hx-add', form={'title': title, 'author': author}).ok
        for i, url in enumerate(['/search/manual', '/wishlist/manual', '/settings/download'], 1):
            page.goto(url)
            if i == 1:
                page.locator('[name=title]').first.fill('The Wind in the Willows')
                page.locator('[name=author]').first.fill('Kenneth Grahame')
            assert not page.locator('input[type=password]').count()
            page.wait_for_timeout(650)
            page.screenshot(path=path / f'{i:02}.png')
