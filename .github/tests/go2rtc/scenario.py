def capture(p,mode,shot):
    from playwright.sync_api import expect
    api=p.request
    print('version',api.get('/api').json().get('version'))
    assert api.put('/api/streams',params={'name':'Harbour','src':'http://beacon:17982/stream'}).ok
    p.reload();expect(p.locator('#streams')).to_contain_text('Harbour');shot('list')
    p.goto('/add.html');p.locator('#stream').click();p.locator('#stream-form input[name=name]').fill('Breakwater');p.locator('#stream-form input[name=src]').fill('rtsp://camera.example:554/live');shot('add')
    p.goto('/stream.html?src=Harbour&mode=mjpeg');p.wait_for_function('document.querySelector("video")?.poster?.startsWith("data:image/jpeg")');shot('boat')
