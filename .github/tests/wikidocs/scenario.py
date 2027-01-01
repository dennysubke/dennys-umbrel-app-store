from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    ctx=browser.new_context(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page=ctx.new_page()
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import os
    fresh=True
    password=os.environ.pop('pass')+'!Q7'
    api=page.context.request
    account='editor@example.org'
    credentials=dict(account=account,password=password)
    if fresh:
        assert api.post(origin+'/api/initialize',data=dict(credentials,title='Garden Journal',firstname='Robin',lastname='Reed')).status==204
    assert api.get(origin+'/api/health').status==204
    token=api.post(origin+'/api/authenticate',data=credentials).json()['jwt']
    auth={'Authorization':'Bearer '+token}
    for path,title,note in [('/seedlings','Seedling calendar','## March  •  Start indoors\n\nSow **tomatoes** in shallow trays. Keep the soil moist until the first leaves unfold.\n\n- Label each variety\n- Rotate the trays every morning\n- Check drainage after watering\n\n## April  •  Move to the greenhouse\n\nHarden off the seedlings for a week before transplanting.'),('/soil','Soil preparation','Mix leaf compost into the soil before planting.'),('/herbs','Kitchen herbs','Basil prefers warm soil and a sunny windowsill.')]:
        url=origin+'/api/document'
        if fresh:assert api.post(url,params={'path':path},headers=auth,data={'raw':'---yaml\ntitle: '+title+'\n---\n'+note}).status==204
        assert api.get(url,params={'path':path},headers=auth).json()['metadata']['title']==title
    page.goto(origin+'/#/authenticate')
    page.locator('#account').fill(account)
    page.locator('#password').fill(password)
    page.locator('#password').press('Enter')
    page.wait_for_function("!!localStorage.getItem('JWT')")
    tab=page.context.new_page()
    tab.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
    page=tab
    page.goto(origin+'/#/seedlings')
    page.locator('app-document-viewer article > h1').filter(has_text='Seedling calendar').wait_for()
    def snap(name):
        page.evaluate('document.fonts.ready')
        assert token not in page.locator('body').inner_text()
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    snap('guide')
    page.goto(origin+'/#/search?q=soil')
    page.locator('.search-results').wait_for()
    snap('search')
    page.goto(origin+'/#/accounts')
    page.locator('.accounts-table tbody tr').first.wait_for()
    snap('accounts')
