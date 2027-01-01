import sys,time


def verify(page,phase,fixture,version):
    password=sys.stdin.readline().strip()
    assert password and version=='0.7.2'
    password+='!Q7'
    fresh=phase=='install'
    origin=page.evaluate('location.origin')
    api=page.context.request
    url=origin+'/api/categories'
    assert api.get(url).status==401
    if fresh:
        page.goto(origin+'/')
        page.locator('#setup-email').fill('reader@example.org')
        page.locator('#setup-password').fill(password)
        page.locator('#setup-confirm-password').fill(password)
        with page.expect_response(lambda r:r.url.endswith('/api/auth/setup') and r.request.method=='POST') as result:
            page.locator('button[type=submit]').click()
        assert result.value.ok, result.value.status
        page.locator('#setup-email').wait_for(state='detached')
    else:
        response=api.post(origin+'/api/login',data={'email':'reader@example.org','password':password})
        assert response.ok, response.status
        page.evaluate("token=>localStorage.setItem('auth_token',token)",response.json()['token'])
    assert page.evaluate("!!localStorage.getItem('auth_token')")
    headers={'Authorization':'Bearer '+page.evaluate("localStorage.getItem('auth_token')")}
    xml=b'<opml version="2.0"><head><title>Library</title></head><body><outline text="Peaks" type="rss" htmlUrl="https://peaks.invalid/" xmlUrl="https://peaks.invalid/rss"/></body></opml>'
    upload={'file':{'name':'library.opml','mimeType':'text/xml','buffer':xml}}
    preview=api.post(origin+'/api/opml/preview',headers=headers,multipart=upload)
    assert preview.ok and preview.json()['totalCount']==1
    if fresh:
        assert api.post(url,headers=headers,data={'name':'Alpine journals'}).status==201
        imported=api.post(origin+'/api/opml',headers=headers,multipart=upload)
        assert imported.ok and imported.json()['imported']==1
    assert any(c['name']=='Alpine journals' for c in api.get(url,headers=headers).json()['categories'])
    assert 'peaks.invalid/rss' in api.get(origin+'/api/opml',headers=headers).text()
    page.goto(origin+'/inbox')
    page.get_by_text('Peaks',exact=True).filter(visible=True).first.wait_for()
    for _ in range(45):
        if api.get(origin+'/api/health').json()['searchReady']:
            break
        time.sleep(1)
    else:
        raise AssertionError('Search index unavailable')
