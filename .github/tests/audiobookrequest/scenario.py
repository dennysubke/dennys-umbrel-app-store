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
