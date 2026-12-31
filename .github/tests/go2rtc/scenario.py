import sys,ipaddress
from pathlib import Path
from playwright.sync_api import expect

def verify(page,phase,fixture,version):
    host=str(ipaddress.IPv4Address(sys.stdin.readline().strip()))
    src=f'http://{host}:17982/stream'
    try:
        api=page.request
        assert api.get('/api').json()['version']==version
        if phase=='install':
            page.goto('/add.html')
            page.locator('#stream').click()
            form=page.locator('#stream-form')
            form.locator('[name=name]').fill('Harbour')
            form.locator('[name=src]').fill(src)
            with page.expect_response(lambda r:'/api/streams?' in r.url and r.request.method=='PUT') as response:
                form.get_by_role('button',name='add',exact=True).click()
            assert response.value.ok
        page.goto('/')
        expect(page.locator('#streams')).to_contain_text('Harbour')
        assert 'Harbour' in api.get('/api/streams').json()
        assert src in api.get('/api/config').text()
        page.goto('/stream.html?src=Harbour&mode=mjpeg')
        page.wait_for_function('document.querySelector("video")?.poster?.startsWith("data:image/jpeg")')
        first=page.eval_on_selector('video','e=>e.poster')
        assert len(first)>4000
        page.wait_for_function('x=>document.querySelector("video").poster.length>4000 && document.querySelector("video").poster!==x',arg=first)
        print(phase,'network camera saved and changing MJPEG frames received')
    except Exception:
        Path('diagnostics').mkdir(exist_ok=True)
        if page.url.split('?')[0].endswith(('/stream.html','/add.html','/')):
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,#streams')])
        print(phase,'players:',page.locator('video').count())
        raise
