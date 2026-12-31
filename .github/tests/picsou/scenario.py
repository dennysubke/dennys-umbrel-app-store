import sys
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect


def check_account(rows):
    row, = [a for a in rows if a['name']=='Harbor lights']
    assert row['isManual'] is True and row['currency']=='EUR'
    assert Decimal(str(row['currentBalance']))==Decimal('1840.75')
    return row['id']


def verify(p,phase,fixture,version):
    password='Az!9'+sys.stdin.readline().strip()
    assert len(password)>32
    try:
        origin='https://'+urlsplit(p.url).netloc
        p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
        def api(method,path,code=200,data=None):
            r=p.request.fetch('/api/'+path,method=method,headers={'Origin':origin},data=data,max_redirects=0)
            print(method,path,r.status)
            assert r.status==code
            if code!=204: return r.json()
        user=dict(username='harbor',password=password)
        status=api('GET','setup/status')
        if phase=='install':
            assert status['state']=='PENDING_ADMIN' and status['needsSetup']
            api('POST','setup/admin',data=user)
            api('POST','setup/complete',204)
        assert api('GET','setup/status')['state']=='COMPLETE'
        assert api('POST','auth/login',data=user)['role']=='ADMIN'
        assert api('GET','telemetry/config')['available'] is False
        if phase=='install':
            created=api('POST','accounts',201,dict(name='Harbor lights',type='CHECKING',currency='EUR',isManual=True,currentBalance=1840.75))
            assert created['id']>0
        ident=check_account(api('GET','accounts'))
        history=api('GET',f'accounts/{ident}/history')
        assert any(Decimal(str(item['balance']))==Decimal('1840.75') for item in history)
        p.goto('/accounts')
        expect(p.get_by_role('main').get_by_text('Harbor lights',exact=True).first).to_be_visible(timeout=35000)
        print(phase,'validated manual balance, snapshot and signed-in accounts view')
    except Exception as exc:
        import traceback
        print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,[role=alert],canvas')])
        raise AssertionError('Picsou check failed') from None
