import uuid,secrets,re
from playwright.sync_api import expect


def call(p,path,data=None,token=None):
    url='/api/v1/'+path
    headers={'Authorization':'Bearer '+token} if token else {}
    r=p.request.get(url,headers=headers) if data is None else p.request.post(url,headers=headers,data=data)
    if not r.ok:
        print(path,r.status)
        raise AssertionError('Econumo request failed')
    return r.json()


def setup(p,password):
    address='maya@example.test'
    call(p,'user/register-user',dict(name='Maya',email=address,password=password))
    token=call(p,'user/login-user',dict(username=address,password=password))['token']
    call(p,'user/update-analytics',{'enabled':False},token)
    currencies=call(p,'currency/get-currency-list',token=token)['data']['items']
    usd=next(c['id'] for c in currencies if c['code']=='USD')
    folders=call(p,'account/get-folder-list',token=token)['data']['items']
    folder=folders[0]['id'] if folders else ''
    ids=[]
    for name,value in [('Household','1350.40'),('Holiday savings','840'),('Bike repairs','123.50'),('Cash','45')]:
        acc=call(p,'account/create-account',dict(id=str(uuid.uuid4()),currencyId=usd,folderId=folder,name=name,icon='wallet',balance=value),token)['data']['item']
        folder=acc['folderId']
        assert folder
        ids.append(acc['id'])
    call(p,'user/complete-onboarding',{},token)
    return ids


def login(p,password):
    p.goto('/login')
    p.locator('#login-email').fill('maya@example.test')
    p.locator('#login-password').fill(password)
    with p.expect_response(lambda r:r.url.endswith('/user/login-user') and r.request.method=='POST') as logged:
        p.locator('form:has(#login-email) button[type=submit]').click()
    assert logged.value.ok
    p.wait_for_function("location.pathname !== '/login'")
    p.get_by_text('Holiday savings',exact=True).first.wait_for(state='attached')
    expect(p.get_by_text('Holiday savings',exact=True).first).to_be_visible()


def capture(p,mode,shot):
    password=secrets.token_urlsafe(21)+'M7!'
    ids=setup(p,password)
    login(p,password)
    for name,path in [('accounts','/settings/accounts'),('currencies','/settings/currencies'),('wallet','/account/'+ids[0])]:
        p.goto(path)
        p.wait_for_function("name => document.body.innerText.includes(name)",arg={'accounts':'Holiday savings','wallet':'Household','currencies':'Currencies'}[name])
        p.evaluate('document.fonts.ready')
        p.wait_for_function('document.body.innerText.length > 100')
        shot(name)
