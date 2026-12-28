def verify(page, phase, fixture, version):
    import os
    from playwright.sync_api import expect
    page.get_by_label('Token', exact=True).fill(os.environ.pop('DIARY_PASS'))
    page.locator('#login-button').click()
    page.locator('#Shell').wait_for()
    if phase == 'install':
        page.locator('#openQuickAddModal').click()
        form = page.locator('[id="modal-navbar.quickAddModalVisibility"]')
        form.get_by_placeholder('Calories').fill('250')
        form.get_by_placeholder('Protein').fill('20')
        form.locator('#SubmitButton').click()
    expect(page.locator('.item-quick-log')).to_have_count(1)
    expect(page.locator('.item-quick-log')).to_contain_text('250')
