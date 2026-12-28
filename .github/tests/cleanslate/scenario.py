def verify(page, phase, fixture, version):
    import os
    from playwright.sync_api import expect
    # On a fresh browser the version check unregisters the worker and
    # reloads the document once. Don't type into the outgoing document.
    page.wait_for_function("performance.getEntriesByType('navigation')[0].type === 'reload' && !!localStorage.getItem('version')")
    page.get_by_label('Token', exact=True).fill(os.environ.pop('DIARY_PASS'))
    with page.expect_response(lambda r: r.url.endswith('/auth/login')) as r:
        page.locator('#login-button').click()
    assert r.value.ok
    if phase == 'install':
        page.locator('#Shell').wait_for()
        page.locator('#openQuickAddModal').click()
        form = page.locator('[id="modal-navbar.quickAddModalVisibility"]')
        form.get_by_placeholder('Calories').fill('250')
        form.get_by_placeholder('Protein').fill('20')
        form.get_by_placeholder('Food (Optional)').fill('Yogurt with berries')
        form.get_by_placeholder('Food (Optional)').press('Enter')
    expect(page.locator('.item-quick-log')).to_have_count(1)
    expect(page.locator('.item-quick-log')).to_contain_text('250')
    expect(page.locator('.item-quick-log')).to_contain_text('Yogurt with berries')
