import sys


def verify(page, phase, fixture, version):
    password=sys.stdin.readline().strip()
    assert password and version=='0.10.6'
    create=phase=='install'
    page.goto('/login')
    page.locator('#username').fill('admin@example.org')
    page.locator('#password').fill(password)
    page.locator('button[type=submit]').click()
    page.wait_for_url('**/')
    if create:
        page.goto('/locations/new')
        page.get_by_label('Name',exact=True).fill('Stone Cellar')
        page.get_by_role('button',name='Save',exact=True).click()
        page.wait_for_url('**/locations')
    else:
        page.goto('/locations')
    page.get_by_text('Stone Cellar',exact=True).first.wait_for()
