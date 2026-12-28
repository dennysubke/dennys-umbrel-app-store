def verify(page, phase, fixture, version):
    if phase == 'install':
        page.goto('/onboarding/account')
        page.locator('#admin-name').wait_for()
        assert page.locator('#admin-email').is_visible()
        assert page.locator('#admin-password').is_visible()
    else:
        page.get_by_text('Meadow Studio', exact=False).first.wait_for()
        assert 'Meadow Studio' in page.locator('body').inner_text()
