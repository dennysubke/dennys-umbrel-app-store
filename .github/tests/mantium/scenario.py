def verify(page, phase, fixture, version):
    empty = page.get_by_text('Your library is empty.', exact=False).first
    empty.wait_for()
    assert empty.is_visible()
    assert page.locator('[data-testid="stException"]').count() == 0
