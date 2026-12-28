import os


def verify(page, phase, fixture, version):
    api = page.context.request
    assert api.get('/api/ui/config').status == 401
    page.get_by_placeholder('Username').fill('admin')
    page.get_by_placeholder('Password').fill(os.environ.pop('EXPLO_TEST_PASS'))
    page.locator('form button').last.click()
    page.get_by_text('Discovery mode', exact=True).wait_for()
    if phase == 'install':
        page.locator('#lb-user').fill('samplelistener')
        page.locator('#lb-user-token').fill('offline-fixture')
        page.get_by_text('API', exact=True).click()
        page.get_by_text('Next →').click()
        page.get_by_text('Which media system do you use?').wait_for()
    result = api.get('/api/ui/config')
    assert result.ok and result.json()['values']['LISTENBRAINZ_USER'] == 'samplelistener'
    assert result.json()['sources']['LISTENBRAINZ_USER'] == 'file'
