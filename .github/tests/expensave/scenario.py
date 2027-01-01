import datetime, secrets


def register(api, password):
    result=api.post('/api/auth/register',data=dict(email='studio@example.org',password=password,confirmPassword=password,fullName='River Studio'))
    assert result.ok, result.status
    result=api.post('/api/auth/login',data=dict(email='studio@example.org',password=password))
    assert result.ok,result.status
    auth={'Content-Type':'application/json','Authorization':'Bearer '+result.json()['token']}
    response=api.get('/api/calendar',headers=auth)
    assert response.ok, response.status
    calendars=response.json()
    if isinstance(calendars,dict):
        calendars=list(calendars.values())
    assert all(isinstance(c,dict) and 'name' in c for c in calendars)
    calendar=next(c['id'] for c in calendars if c['name']=='Personal')
    return auth,calendar


def add(api,auth,calendar,name,color,items):
    result=api.post('/api/category',headers=auth,data=dict(name=name,color=color))
    assert result.ok, result.status
    category=result.json()['id']
    for day,label,amount in items:
        when=(datetime.date.today().replace(day=1)-datetime.timedelta(days=1)).replace(day=day).isoformat()+' 12:00:00'
        r=api.post('/api/expense',headers=auth,data=dict(label=label,calendar=calendar,category=category,createdAt=when,amount=amount,confirmed=True))
        assert r.ok,r.status


def login(page,password):
    page.goto('/ui/')
    page.locator('#input-email').fill('studio@example.org')
    page.locator('#input-password').fill(password)
    page.locator('button[type=submit]').click()
    page.wait_for_url('**/calendar**')
    page.locator('nb-action[icon="bar-chart-outline"]').first.wait_for()


if __name__=='__main__':
    from browser import launch, sync_playwright
    import sys
    origin=sys.argv[1]
    password=secrets.token_hex(10)+'Q1!'
    with sync_playwright() as pw:
        api=pw.request.new_context(base_url=origin)
        auth,calendar=register(api,password)
        add(api,auth,calendar,'Market','#46b399',[(3,'Groceries',-45),(9,'Tea',-14),(17,'Bakery',-21),(22,'Pears',-9)])
        add(api,auth,calendar,'Travel','#596ce8',[(2,'Train',-68),(7,'Metro',-15),(19,'Ferry',-26)])
        add(api,auth,calendar,'Studio','#d57548',[(4,'Ink',-35),(12,'Paper',-64),(23,'Brushes',-18)])
        add(api,auth,calendar,'Home','#a56bcc',[(1,'Rent',-560),(11,'Heat',-84),(26,'Water',-42)])
        add(api,auth,calendar,'Studio fees','#5eac60',[(1,'Salary',1760)])
        browser=launch(pw)
        page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
        page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
        def snap(label):
            page.wait_for_load_state('networkidle')
            page.evaluate('document.fonts.ready')
            page.screenshot(path='screens/'+label+'.png',animations='disabled')
        login(page,password)
        page.locator('app-header-nav-buttons button:visible').first.click()
        page.locator('.expense-label').filter(has_text='Groceries').first.wait_for()
        snap('calendar')
        page.locator('#sidebar-toggler').click()
        page.locator('nb-sidebar.expanded').wait_for()
        page.locator('nb-action[icon="pricetags-outline"]').first.click()
        page.locator('nb-dialog-container').wait_for()
        page.locator('nb-dialog-container nb-list-item').first.wait_for()
        page.evaluate('Promise.all(document.getAnimations().filter(a=>a.effect.getTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{})))')
        snap('categories')
        page.reload()
        page.locator('#sidebar-toggler').click()
        page.locator('nb-sidebar.expanded').wait_for()
        page.locator('nb-action[icon="bar-chart-outline"]').first.click()
        page.locator('app-reports-daily-expenses').wait_for()
        page.locator('canvas').first.wait_for()
        area=page.locator('app-reports-daily-expenses')
        area.get_by_text('Last month',exact=True).click()
        page.wait_for_function("[...document.querySelectorAll('app-reports-daily-expenses strong')].some(item=>/[1-9]/.test(item.textContent))")
        page.wait_for_function("() => [...document.querySelectorAll('canvas')].some(c=>c.width>100)")
        snap('reports')
        browser.close()
