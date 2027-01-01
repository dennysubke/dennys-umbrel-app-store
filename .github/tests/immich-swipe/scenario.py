import sys, re


def access(page, key):
    page.locator('#serverUrl').fill('https://umbrel.local')
    page.locator('#apiKey').fill(key)
    page.locator('form button[type=submit]').click()
    page.get_by_role('button', name='Start swiping').click()
    page.get_by_role('button', name='Start swiping').wait_for(state='detached')
    page.locator('[role=status].opacity-0').wait_for(state='attached')
    page.locator('img[alt^="Lake-"]').first.evaluate('(image) => image.decode()')


def verify(page, phase, fixture, version):
    key=sys.stdin.readline().strip()
    assert len(key)>18 and version=='1.0'
    origin=page.evaluate('location.origin')
    assert page.request.get('/api/users/me',max_redirects=0).status in (401,403)
    marker=fixture/'favorite-id'
    if phase=='install':
        access(page,key)
        with page.expect_response(lambda r:r.request.method=='PUT' and r.url.startswith(origin+'/api/assets/')) as changed:
            page.get_by_role('button',name='Toggle favorite').click()
        assert changed.value.ok
        asset=changed.value.url.rsplit('/',1)[1]
        assert re.fullmatch('[a-f0-9-]{36}',asset)
        marker.write_text(asset)
    else:
        asset=marker.read_text()
        page.locator('img[alt^="Lake-"]').first.evaluate('(image) => image.decode()')
    page.wait_for_function("id => Object.keys(localStorage).some(k => k.startsWith('immich-swipe-reviewed:') && JSON.parse(localStorage[k]).kept.includes(id))",arg=asset)
    reply=page.request.get('/api/assets/'+asset,headers={'x-api-key':key},max_redirects=0)
    assert reply.ok and reply.json()['isFavorite'] is True
    page.get_by_role('button',name='Add to album',exact=True).click()
    page.get_by_text('Lake postcards',exact=True).first.wait_for()
