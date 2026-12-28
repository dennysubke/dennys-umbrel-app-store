import os


def verify(page, phase, fixture, version):
    credential = os.environ.pop('APP_TEST_PASS')
    if phase == 'install':
        form = page.locator('.phx-connected #setup-form')
        form.locator('input[name$="[username]"]').fill('librarian')
        form.locator('input[type=email]').fill('librarian@example.org')
    else:
        form = page.locator('#login-form')
        form.locator('input[type=text]').fill('librarian')
    form.locator('input[type=password]').fill(credential)
    form.locator('button[type=submit]').click()
    page.wait_for_url('**/', wait_until='domcontentloaded')
    page.goto('/movies')
    page.locator('.phx-connected').first.wait_for()
    assert page.url.endswith('/movies')
