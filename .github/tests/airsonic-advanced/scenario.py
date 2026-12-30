from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    expect(page.locator('#j_username')).to_be_visible(timeout=60000)
    page.fill('#j_username','admin')
    page.fill('[name=j_password]','admin')
    page.click('input[type=submit]')
    expect(page.locator('#j_username')).to_have_count(0)
    def api(name, /, **params):
        res = page.request.post('/rest/'+name+'.view', form=dict(u='admin', p='admin', v='1.16.1', c='UmbrelTest', f='json', **params))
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
    api('stream', id=str(songs[0]['id']), format='raw')
    if phase == 'install':
        api('createPlaylist',name='Morning Light',songId=str(songs[0]['id']))
        api('star',albumId=str(songs[0]['albumId']))
    playlists = api('getPlaylists')['playlists']['playlist']
    entry = next(p for p in playlists if p['name']=='Morning Light')
    assert entry['songCount']==1
    page.goto('/gettingStarted.view?hide')
    page.goto('/')
    expect(page.locator('iframe#main')).to_be_visible()
    main=page.locator('iframe#main').element_handle().content_frame()
    main.goto('/home.view?listType=newest')
    expect(main.locator('body')).to_contain_text('Meridian')
    for i,url in enumerate([None,'/playlist.view?id='+str(entry['id']),'/personalSettings.view'],1):
        if url:
            assert main.goto(url).ok
        page.wait_for_timeout(2200)
        page.screenshot(path=f'shots/{i}.png')
