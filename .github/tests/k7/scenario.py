import re, time
from playwright.sync_api import expect


def until_indexed(fetch,limit=135,pause=2):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        stats=fetch()
        if any(s['fileCount']==1 for s in stats):return
        time.sleep(pause)
    raise TimeoutError('Waiting for one scanned file')


def exercise(page,phase,password,shot,setup):
    origin=page.evaluate('location.origin')
    fresh=phase=='install'
    route='/setup' if fresh else '/sign-in'
    page.goto(origin+route)
    form=page.locator('form').filter(has=page.locator('input[autocomplete=username]'))
    form.locator('input[autocomplete=username]').fill('admin')
    if fresh:
        # The setup form posts server-side. Check the actual controls, not private Blazor properties.
        for selector in ('#pw-setup','#pw-confirm-setup','input[name="Input.SetupToken"]'):
            expect(form.locator(selector)).to_be_editable()
        form.locator('#pw-setup').fill(password)
        form.locator('#pw-confirm-setup').fill(password)
        assert form.evaluate("f => {const a=f.querySelector('#pw-setup'), b=f.querySelector('#pw-confirm-setup');return a.value.length>=32 && a.value===b.value}")
        form.locator('input[name="Input.SetupToken"]').fill(setup)
    else:
        form.locator('#pw-login').fill(password)
    with page.expect_response(lambda r:r.request.method=='POST' and route in r.url) as reply:
        form.locator('button[type=submit]').click()
    assert reply.value.status in (200,302,303)
    page.wait_for_url(lambda url:route not in url)
    assert any('Identity.Application' in c['name'] and c['secure'] and c['httpOnly'] for c in page.context.cookies())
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


def verify(page,phase,fixture,version):
    import sys
    assert version in ('1.21.1','1.21.1-patch.1') and phase in ('install','upgrade','restart')
    password=sys.stdin.readline().strip()
    setup=sys.stdin.readline().strip()
    assert min(len(password),len(setup))>=32
    exercise(page,phase,password,lambda name:None,setup)
