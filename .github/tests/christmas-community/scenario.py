def verify(page, phase, fixture, version):
    import os
    from urllib.parse import urlsplit
    password = os.environ.pop('APP_TEST_PASS')
    if phase == 'install':
        page.locator('input[name=adminUsername]').fill('Robin')
        page.locator('input[name=adminPassword]').fill(password)
        page.locator('form input[type=submit]').first.click()
    page.goto(urlsplit(page.url)._replace(path='/login', query='', fragment='').geturl())
    page.locator('input[name=username]').fill('Robin')
    page.locator('input[name=password]').fill(password)
    page.locator('form input[type=submit]').first.click()
    page.locator('.box a[href="/wishlist/Robin"]').first.click()
    def add(name, note):
        form = page.locator('#addWishlistItem')
        form.locator('[name=itemUrlOrName]').fill(name)
        form.locator('[name=note]').fill(note)
        form.locator('input[type=submit]').first.click()
        page.get_by_text(name, exact=True).filter(visible=True).first.wait_for()
    if phase == 'install':
        add('Stoneware coffee mug', 'Forest green, with a large handle')
    page.get_by_text('Stoneware coffee mug', exact=True).filter(visible=True).first.wait_for()
    assert urlsplit(page.url).path.rstrip('/') == '/wishlist/Robin'
