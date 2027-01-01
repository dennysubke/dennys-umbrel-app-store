import datetime, hashlib, hmac, sys
from playwright.sync_api import expect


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
        when=datetime.date.today().replace(day=day).isoformat()+' 12:00:00'
        r=api.post('/api/expense',headers=auth,data=dict(label=label,calendar=calendar,category=category,createdAt=when,amount=amount))
        assert r.ok,r.status


def login(page,password):
    page.goto('/ui/')
    page.locator('#input-email').fill('studio@example.org')
    page.locator('#input-password').fill(password)
    page.locator('button[type=submit]').click()
    page.wait_for_url('**/calendar**')
    page.locator('nb-action[icon="bar-chart-outline"]').first.wait_for()


def verify(page, phase, fixture, version):
    owner=sys.stdin.readline().strip()
    assert owner
    password=hmac.new(owner.encode(),b'isolated budget',hashlib.sha256).hexdigest()[:20]+'Q1!'
    api=page.request
    if phase=='install':
        auth,calendar=register(api,password)
        add(api,auth,calendar,'Studio supplies','#596ce8',[(12,'Watercolors',-42)])
    login(page,password)
    expect(page.locator('.expense-label').filter(has_text='Watercolors').first).to_be_visible()
    page.locator('#sidebar-toggler').click()
    page.locator('nb-sidebar.expanded').wait_for()
    page.locator('nb-action[icon="pricetags-outline"]').first.click()
    expect(page.locator('nb-dialog-container').get_by_text('Studio supplies',exact=True)).to_be_visible()
