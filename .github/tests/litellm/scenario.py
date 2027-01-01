from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import os,re
    from playwright.sync_api import expect
    api=page.context.request
    auth={'Authorization':'Bearer '+os.environ.pop('LITELLM_MASTER_KEY')}
    for team,budget in [('Orbit Studio',250),('Index Lab',125),('Cedar Research',400),('Atlas Editors',75)]:
        resp=api.post(origin+'/team/new',headers=auth,data={'team_alias':team,'max_budget':budget,'budget_duration':'30d'},max_redirects=0)
        assert resp.ok,resp.status
    page.goto('/ui/login/',wait_until='domcontentloaded')
    page.locator('input[autocomplete=username]:visible').fill('admin')
    field=page.locator('input[type=password]:visible')
    field.fill(os.environ.pop('UI_PASSWORD'))
    page.locator('button[type=submit]:visible').click()
    field.wait_for(state='hidden')
    page.wait_for_url(re.compile('/ui/(?!login).*'),wait_until='domcontentloaded')
    for path,match in [('teams','Orbit Studio'),('usage','Total Spend|Daily Spend|Total Requests'),('playground','Chat Mode|Select Model|Select a model'),('models-and-endpoints','Add Model|Add a Model|Model Name'),('budgets','Create Budget|Budget Name|Add Budget')]:
        page.goto('/ui/'+path+'/',wait_until='domcontentloaded')
        try: page.get_by_text(re.compile(match,re.I)).first.wait_for(timeout=12000)
        except Exception: print('Check view',path)
        page.evaluate('document.fonts.ready')
        assert not page.locator('input[type=password]:visible').count()
        assert not re.search(r'sk-[a-zA-Z0-9]{8}',page.locator('body').inner_text())
        page.screenshot(path='screens/'+path+'.png',animations='disabled')
    browser.close()
