from pathlib import Path
import sys,time
from playwright.sync_api import expect


def result(r):
    obj=r.json()
    if not r.ok or obj.get('success') is not True:
        print('server rejected request',r.status,str(obj.get('error',{}).get('errorCode',''))[:8].isdigit())
        raise AssertionError('API response failed')
    return obj['result']


def ledger(a,account_id):
    assert a['id']==account_id and a['name']=='Museum fund'
    assert a['balance']=='2575' and a['currency']=='USD'


def verify(p,phase,fixture,version):
    password=sys.stdin.readline().strip()
    assert len(password)>=32
    api=p.request
    ids=fixture/'cash-id'
    tz={'X-Timezone-Offset':'0','X-Timezone-Name':'UTC'}
    try:
        health=result(api.get('/healthz.json'))
        assert health['status']=='ok' and health['version'].lstrip('v')==version
        assert api.get('/api/v1/accounts/list.json').json()['success'] is False
        if phase=='install':
            user=dict(username='studio',email='studio@example.org',nickname='Studio',password=password,language='en',defaultCurrency='USD',categories=[])
            result(api.post('/api/register.json',data=user,headers=tz))
        p.goto('/desktop#/login')
        p.locator('input[autocomplete=username]').fill('studio')
        p.locator('input[autocomplete=current-password]').fill(password)
        with p.expect_response(lambda r:r.url.endswith('/api/authorize.json') and r.request.method=='POST') as logged:
            p.get_by_role('button',name='Log In',exact=True).click()
        auth=result(logged.value)
        p.wait_for_function("location.hash !== '#/login'")
        headers={**tz,'Authorization':'Bearer '+auth['token']}
        if phase=='install':
            data=dict(name='Museum fund',type=1,category=1,icon='1',iconType=0,color='c47542',currency='USD',balance='2575',balanceTime=int(time.time())-120)
            created=result(api.post('/api/v1/accounts/add.json',headers=headers,data=data))
            assert created['id'].isdigit() and int(created['id'])>0
            ids.write_text(created['id'])
        account_id=ids.read_text()
        ledger(result(api.get('/api/v1/accounts/get.json?id='+account_id,headers=headers)),account_id)
        p.goto('/desktop#/account/list')
        p.reload()
        expect(p.locator('.account-name:visible').filter(has_text='Museum fund').first).to_be_visible(timeout=30000)
        print(phase,'verified login, cash ledger and exact opening balance')
    except Exception as exc:
        print(phase,type(exc).__name__,'line',exc.__traceback__.tb_lineno,'fields',p.locator('input:visible').count())
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,[role=alert],canvas')])
        raise AssertionError('Ledger check failed') from None
