from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    expect(page.locator('#j_username')).to_be_visible(timeout=60000)
    page.fill('#j_username','admin')
    page.fill('[name=j_password]','admin')
    page.click('input[type=submit]')
    expect(page.locator('#j_username')).to_have_count(0)
    def api(name, /, **params):
        res = page.request.post('/rest/'+name+'.view', form=dict(u='admin', p='admin', v='1.16.1', c='Library', f='json', **params))
        assert res.ok, (name,res.status)
        if name == 'stream':
            assert len(res.body()) > 10000
            return
        value = res.json()['subsonic-response']
        assert value['status'] == 'ok', (name,value.get('error',{}).get('code'))
        return value
    if phase == 'install':
        api('startScan')
    for _ in range(40):
        songs = api('search3', query='Dawn')['searchResult3'].get('song', [])
        if len(songs) == 8:
            break
        page.wait_for_timeout(1500)
    assert len(songs) == 8
    if phase == 'install':
        api('createPlaylist',name='Morning Light',songId=str(songs[0]['id']))
        api('star',albumId=str(songs[0]['albumId']))
    playlists = api('getPlaylists')['playlists']['playlist']
    entry = next(p for p in playlists if p['name']=='Morning Light')
    assert entry['songCount']==1
    page.goto('/gettingStarted.view?hide')
    page.goto('/index.view')
    top=page.frame_locator('#upper')
    main=page.frame_locator('#main')
    expect(top.locator('#connectionStatus')).to_contain_text('Connected')
    page.wait_for_function('window.playQueue && window.playQueue.player && window.playQueue.player.tech')
    page.wait_for_timeout(1500)
    top.get_by_text('Home',exact=True).first.click()
    expect(main.locator('body')).to_contain_text('Meridian',timeout=20000)
    for i, label in enumerate(['Home','Playlists','Settings'],1):
        if i>1:
            top.get_by_text(label,exact=True).first.click()
        page.wait_for_timeout(2200)
        page.screenshot(path=f'shots/{i}.png')
    api('stream', id=str(songs[0]['id']), format='raw')
