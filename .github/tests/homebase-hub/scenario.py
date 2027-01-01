from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    password=secrets.token_urlsafe(24)
    action='setup'
    api=page.context.request
    url=origin+'/web/hub/core/api.php?action='
    assert api.get(url+'state').ok
    res=api.post(url+action,headers={'Origin':origin},data={'password':password,'siteName':'Paper Kite'},max_redirects=0)
    assert res.ok and res.json()['ok'],res.status
    page.goto('/web/tasks/',wait_until='domcontentloaded')
    page.wait_for_function('window.HUB && HUB.isAdmin && HUB.isAdmin() && typeof openEditor === "function"')
    def add(name):
        page.locator('#qadd').fill(name)
        with page.expect_response(lambda x:x.request.method=='POST' and x.url==origin+'/web/tasks/api.php') as saved:
            page.locator('#qadd').press('Enter')
        assert saved.value.ok
        assert any(row['name']==name for row in api.get(origin+'/web/tasks/api.php').json()['tasks'])
    for name in ['Sketch the orchard map','Proofread the field guide','Collect paper samples','Pack the trail camera']:
        add(name)
    for path in ['tasks','home','tools','links']:
        page.goto('/web/'+path+'/',wait_until='load')
        page.wait_for_function('window.HUB && HUB.isAdmin && HUB.isAdmin()')
        if path=='tasks': page.get_by_text('Collect paper samples',exact=False).first.wait_for()
        page.evaluate('document.fonts.ready')
        assert not page.locator('input[type=password]:visible').count()
        page.screenshot(path='screens/'+path+'.png',animations='disabled')
    browser.close()
