def verify(page, phase, fixture, version):
    if phase == 'install':
        page.get_by_text('Set up ghstats', exact=True).wait_for()
        assert 'github-token' in page.locator('body').inner_text()
        return
    page.get_by_text('No repositories match', exact=False).first.wait_for()
    assert version in page.locator('body').inner_text()
    assert page.goto(page.url.split('?')[0].rstrip('/') + '/cards').ok
    page.get_by_text('Top stars', exact=True).first.wait_for()
