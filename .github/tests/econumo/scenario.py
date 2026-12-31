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


from pathlib import Path
from decimal import Decimal
import sys


def verify_accounts(items,ids):
    actual={x['id']:(x['name'],Decimal(x['balance']),x['currency']['code']) for x in items}
    assert len(ids)==len(actual)==4
    for k,name,value in zip(ids,['Household','Holiday savings','Bike repairs','Cash'],['1350.40','840','123.50','45']):
        assert actual[k]==(name,Decimal(value),'USD')


def verify(p,phase,fixture,version):
    password=sys.stdin.readline().strip()+'M7!'
    assert len(password)>32
    try:
        health=p.request.get('/health')
        assert health.json()['data']['database'] is True
        policy=p.request.get('/login').headers['content-security-policy']
        assert "script-src 'self' 'unsafe-inline'; connect-src 'self';" in policy
        assert p.request.get('/api/v1/account/get-account-list').status==401
        path=fixture/'account-ids'
        if phase=='install':
            ids=setup(p,password)
            path.write_text(' '.join(ids))
        ids=path.read_text().split()
        login(p,password)
        token=call(p,'user/login-user',dict(username='maya@example.test',password=password))['token']
        verify_accounts(call(p,'account/get-account-list',token=token)['data']['items'],ids)
        p.goto('/settings/accounts')
        expect(p.get_by_text('Bike repairs',exact=True).first).to_be_visible(timeout=30000)
        print(phase,'verified sign-in, collector restrictions and four USD account balances')
    except Exception as exc:
        import traceback
        print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,[role=alert],canvas')])
        raise AssertionError('Econumo check failed') from None
