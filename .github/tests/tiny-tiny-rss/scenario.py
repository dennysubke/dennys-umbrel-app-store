import os


def verify(page, phase, fixture, version):
    page.locator('input[name="login"]').fill('admin')
    password = page.locator('input[name="password"]')
    password.fill(os.environ.pop('READER_PASS'))
    password.press('Enter')
    page.locator('#feedTree').wait_for(state='visible')
    assert page.locator('#headlines-frame').count() == 1
    page.get_by_text('Weekend reading', exact=True).first.wait_for(state='visible')
