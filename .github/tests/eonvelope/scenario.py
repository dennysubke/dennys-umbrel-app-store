import os


def verify(page, phase, fixture, version):
    page.goto('/users/login/')
    page.fill('input[name=login]', 'admin')
    page.fill('input[name=password]', os.environ.pop('ARCHIVE_TEST_PASSWORD'))
    page.locator('input[name=password]').press('Enter')
    page.wait_for_url('**/dashboard/**')
    assert page.goto('/emails/').ok
    page.get_by_text('Summer exhibition schedule', exact=False).first.wait_for()
