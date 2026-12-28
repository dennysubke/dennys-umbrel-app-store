import os


def verify(page, phase, fixture, version):
    page.locator('#loginUsername').fill('admin')
    page.locator('#loginPassword').fill(os.environ.pop('BOXARR_TEST_PASS'))
    with page.expect_response(lambda r: r.url.endswith('/api/auth/login')) as login:
        page.locator('#loginButton').click()
    assert login.value.ok
    page.locator('#radarrUrl').wait_for()
    assert page.context.request.get('/api/auth/settings').ok
