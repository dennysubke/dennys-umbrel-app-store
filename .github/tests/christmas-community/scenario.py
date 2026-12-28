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
    if phase == 'restart':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        origin = page.evaluate('location.origin')
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
        page.set_viewport_size(dict(width=1200,height=573))
        def shot(n):
            page.evaluate('document.fonts.ready')
            page.wait_for_timeout(800)
            page.mouse.move(2,2)
            page.screenshot(path=path/f'0{n}.png')
        add('Linen bread bag','A drawstring bag for homemade sourdough')
        add('Pocket field guide','Birds of the Pacific Northwest')
        add('Maple rolling pin','French style without handles')
        page.evaluate('window.scrollTo(0,0)')
        shot(2)
        page.locator('[name=itemUrlOrName]').fill('Watercolour sketchbook')
        page.locator('[name=note]').fill('A5 size with cold pressed paper for painting outdoors.')
        page.locator('[name=note]').blur()
        page.evaluate('window.scrollTo(0,document.body.scrollHeight)')
        shot(3)
        for name in ['Avery','James','Mia']:
            page.goto('/admin-settings')
            page.locator('[name=newUserUsername]').fill(name)
            page.locator('[name=newUserUsername]').press('Enter')
            page.wait_for_url('**/edit/'+name)
        page.goto('/')
        page.locator('.box a[href="/wishlist/Robin"]').first.wait_for()
        shot(1)
