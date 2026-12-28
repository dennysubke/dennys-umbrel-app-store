import os


def verify(page, phase, fixture, version):
    email = 'projectionist@example.org'
    password = os.environ.pop('APP_TEST_PASS')
    page.goto('/')
    if phase == 'install':
        # The server-rendered button is visible before Svelte attaches its handler.
        page.wait_for_load_state('networkidle')
        page.get_by_role('button', name='Get Started').click()
        page.locator('#setup-username').wait_for()
        page.locator('#setup-username').fill('projectionist')
        page.locator('#setup-email').fill(email)
        page.locator('#setup-password').fill(password)
        page.locator('#setup-confirm-password').fill(password)
        page.locator('button[type=submit]').click()
        page.get_by_text('Setup Complete!', exact=True).wait_for()
    else:
        page.wait_for_url('**/login*')
        response = page.context.request.post('/api/auth/sign-in/email', data={
            'email': email, 'password': password,
        }, headers={'Origin': page.evaluate('location.origin')})
        assert response.ok
    session = page.context.request.get('/api/auth/get-session')
    assert session.ok and session.json()['user']['email'] == email
