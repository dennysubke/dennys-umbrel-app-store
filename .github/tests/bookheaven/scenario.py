def verify(page, phase, fixture, version):
    import re
    from urllib.parse import urljoin
    profiles = urljoin(page.url, '/profiles')
    if phase == 'install':
        page.goto(profiles)
        page.locator('button.bg-slate-700').click()
        page.wait_for_url('**/profiles/create')
        page.get_by_role('textbox').first.fill('Robin')
        page.get_by_role('button', name=re.compile('^save$', re.I)).click()
    else:
        page.goto(profiles)
        page.get_by_role('button', name='Robin', exact=True).click()
    page.wait_for_url('**/shelf')
    page.locator('a[href="/settings"]:visible').first.click()
    page.wait_for_url('**/settings')
    profile = page.get_by_text('Robin', exact=True).first
    profile.wait_for()
    assert profile.is_visible()
