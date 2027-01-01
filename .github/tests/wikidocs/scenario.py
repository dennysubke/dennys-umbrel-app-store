import sys,secrets


def verify(page,phase,fixture,version):
    password=sys.stdin.readline().strip()+'!Q7'
    assert password and version=='2.0.9'
    fresh=phase=='install'
    origin=page.evaluate('location.origin')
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
    login=page.context.new_page()
    login.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
    page=login
    page.goto(origin+'/#/authenticate')
    page.locator('#account').fill(account)
    page.locator('#password').fill(password)
    with page.expect_response(lambda r:r.url==origin+'/api/authenticate' and r.request.method=='POST') as result:
        page.locator('form.login-form button[type=submit]').click()
    assert result.value.ok
    page.wait_for_function("!!localStorage.getItem('JWT')")
    tab=page.context.new_page()
    tab.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
    page=tab
    page.goto(origin+'/#/seedlings')
    page.locator('app-document-viewer article > h1').filter(has_text='Seedling calendar').wait_for()
