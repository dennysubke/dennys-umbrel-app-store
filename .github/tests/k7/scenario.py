import re, time
from playwright.sync_api import expect


def until_indexed(fetch,limit=135,pause=2):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        stats=fetch()
        if any(s['fileCount']==1 for s in stats):return
        time.sleep(pause)
    raise TimeoutError('Waiting for one scanned file')


def exercise(page,phase,password,shot):
    origin=page.evaluate('location.origin')
    page.goto(origin+'/sign-in')
    page.locator('input[autocomplete=username]').fill('admin')
    page.locator('#pw-login').fill(password)
    with page.expect_response(lambda r:r.request.method=='POST' and '/sign-in' in r.url) as reply:
        page.locator('form button[type=submit]').click()
    assert reply.value.status in (200,302,303)
    page.wait_for_url(lambda url:'/sign-in' not in url)
    def api(path='',data=None):
        url=origin+'/api/libraries'+path
        r=page.request.get(url,max_redirects=0) if data is None else page.request.post(url,headers={'Origin':origin},data=data,max_redirects=0)
        assert r.ok,(r.status,path)
        return r.json()
    library='Sky studies'
    if phase=='install':
        assert not api()
        api(data=dict(title=library,mediaType=1,rootPath='/media/movies',metadataProviderName='tmdb',metadataLanguage='en',metadataFallbackLanguage='en',triggerFileIndexingOnCreation=True,themeSongGenerationEnabled=False,introDetectionEnabled=False,seekbarThumbnailGenerationEnabled=False,chapterExtractionEnabled=False,lyricsDownloadEnabled=False))
    libs=api()
    assert len(libs)==1 and libs[0]['title']==library
    until_indexed(lambda:api('/statistics'))
    print('Library persisted and scanned')
    for name,selector in [('libraries','.library-sheet__value--path'),('dashboard','.dashboard-kpi__value'),('transcoding','.transcoding-panel .k7-select-wrap')]:
        page.goto(origin+'/admin/'+name+('/'+libs[0]['id'] if name=='libraries' else ''))
        page.locator(selector).first.wait_for()
        if name=='libraries':expect(page.locator(selector).first).to_contain_text('/media/movies')
        shot(name)
    print(phase,'verified')


if __name__=='__main__':
    import os
    from browser import launch,sync_playwright
    with sync_playwright() as pw:
        b=launch(pw)
        page=b.new_page(locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce')
        base=os.environ['BASE']+'/'
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
        def shot(name):
            page.mouse.move(1,1)
            page.evaluate('document.fonts.ready')
            assert not page.locator('input[type=password]:visible,[role=dialog]:visible').count()
            assert len(page.locator('body').inner_text())>80
            page.screenshot(path='screens/'+name+'.png',animations='disabled')
        page.goto(base)
        try:exercise(page,'install',os.environ['K7_ADMIN_PASSWORD'],shot)
        except Exception:
            print('forms,dialogs,buttons',*[page.locator(s).count() for s in ['form','[role=dialog]','button']])
            if page.url.startswith(base+'admin/') and not page.locator('input[type=password]').count():
                page.screenshot(path='screens/error.png',mask=[page.locator('input,textarea,[role=dialog]')])
            raise
        finally:b.close()
