def verify(page, phase, fixture, version):
    import os
    from playwright.sync_api import expect
    page.get_by_label('Token', exact=True).fill(os.environ.pop('DIARY_PASS'))
    from urllib.parse import urlsplit
    def response(r):
        u = urlsplit(r.url)
        if u.path in ('/auth/login', '/v1/graphql'):
            print('endpoint', u.port, u.path, r.status, flush=True)
            if u.path == '/v1/graphql' and 'errors' in r.json():
                print('graphql issue', [e.get('extensions',{}).get('code') for e in r.json()['errors']],flush=True)
    page.on('response',response)
    page.on('websocket', lambda ws: print('websocket',urlsplit(ws.url).port,flush=True))
    page.on('pageerror', lambda e: print('browser error',e.name,flush=True))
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
        form.locator('#SubmitButton').click()
    expect(page.locator('.item-quick-log')).to_have_count(1)
    expect(page.locator('.item-quick-log')).to_contain_text('250')
    if phase == 'restart':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1040, 'height': 720})
        def snap(i):
            page.wait_for_timeout(600)
            assert not page.locator('input[type=password]:visible').count()
            page.screenshot(path=path / f'0{i}.png', clip=dict(x=0,y=0,width=1040,height=496))
        expect(page.locator('.item-quick-log')).to_contain_text('Yogurt with berries')
        for idx,(food,cal,protein) in enumerate([('Oats with almond milk','230','8'),('Whole wheat toast','120','5'),('Scrambled eggs','180','14'),('Fresh orange juice','95','2'),('Avocado','110','1')],2):
            page.locator('#openQuickAddModal').click()
            form = page.locator('[id="modal-navbar.quickAddModalVisibility"]')
            form.get_by_placeholder('Calories').fill(cal)
            form.get_by_placeholder('Protein').fill(protein)
            form.get_by_placeholder('Food (Optional)').fill(food)
            form.locator('#SubmitButton').click()
            expect(page.locator('.item-quick-log')).to_have_count(idx)
        snap(1)
        page.locator('#openModal').click()
        page.locator('#StandardAdderSearchbar').fill('Chicken')
        page.locator('[id^="StandardAdderSearchResult-"]').first.wait_for()
        snap(2)
        page.locator('#StandardAdderSearchbar').fill('Bananas')
        item = page.locator('[id^="StandardAdderSearchResult-"]').filter(has=page.get_by_text('Bananas', exact=True)).first
        item.wait_for()
        item.click()
        page.locator('#FractionInputInput').fill('100')
        page.locator('#Select-GRAM').click()
        snap(3)
