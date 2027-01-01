from playwright.sync_api import expect


def exercise(page,phase,password,shot):
    origin=page.evaluate('location.origin')
    api=page.request
    assert api.post(origin+'/v1/register',data={}).status==403
    assert api.get(origin+'/v1/books').status in (401,403)
    page.goto(origin+'/login')
    page.locator('#email1').fill('reader@example.com')
    page.locator('#password1').fill(password)
    with page.expect_response(lambda r:r.url==origin+'/v1/login') as reply:
        page.locator('form button[type=submit]').click()
    assert reply.value.ok
    auth={'Authorization':'Bearer '+reply.value.json()['access_token']}
    page.wait_for_url(origin+'/library**')
    books=[('The Glass Orchard','Mira Rowan',86,240),('Seeds of Winter','Leo Finch',138,184),('A Pocket Atlas of Pears','Ada Grove',24,120)]
    if phase=='install':
        for i,(title,author,cur,total) in enumerate(books):
            record=dict(title=title,author=author,isbn=str(9790000001001+i),current_page=cur,total_pages=total,reading_status='Currently reading')
            r=api.post(origin+'/v1/books',data=record,headers=auth)
            assert r.status==200, r.status
    page.goto(origin+'/library')
    for title,*_ in books:page.get_by_text(title,exact=True).first.wait_for()
    shot('library')
    page.get_by_role('button',name='Update progress',exact=True).first.click()
    field=page.locator('#input_page')
    field.wait_for()
    if phase=='install':
        field.fill('104')
        shot('progress')
        with page.expect_response(lambda r:r.request.method=='PATCH' and '/v1/books/' in r.url) as patch:
            page.get_by_role('button',name='Update',exact=True).click()
        assert patch.value.ok
        field.wait_for(state='hidden')
    else:
        result=api.get(origin+'/v1/books',headers=auth)
        assert result.ok and 'The Glass Orchard' in result.text()
        assert any(book['current_page']==104 for book in result.json()['items'])
    page.goto(origin+'/settings')
    page.get_by_role('tab',name='Interface').click()
    page.get_by_role('tab',name='Interface',selected=True).wait_for()
    shot('interface')


def verify(page,phase,fixture,version):
    import sys
    password=sys.stdin.readline().strip()
    assert len(password)>=32 and version=='1.12.0'
    exercise(page,phase,password,lambda name:None)
