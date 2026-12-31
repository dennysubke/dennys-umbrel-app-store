import re,sys,traceback
from pathlib import Path
from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    p=page
    try:
        password='Az9!'+sys.stdin.readline().strip()
        setup=sys.stdin.readline().strip()
        assert len(password)>32 and len(setup)>=24
        email='robin@example.org'
        api=p.request
        def post(path,data,headers=None):
            r=api.post('/api/v1/'+path,data=data,headers=headers or {})
            assert r.ok and r.json()['success'],r.status
            return r.json()['data']
        login=dict(email=email,password=password)
        origin=p.evaluate('location.origin')
        if phase=='install':
            user=dict(firstName='Robin',lastName='Green',**login)
            post('auth/register',dict(user=user,setupToken=setup))
        auth=post('auth/login',login)
        headers={'Authorization':'Bearer '+auth['token']}
        target='http://127.0.0.1:52345/api/v1/health'
        record=fixture/'monitor-id'
        if phase=='install':
            item=post('monitors',dict(type='http',url=target,name='Health API',interval=60000,isActive=True),headers)
            mid=item.get('_id') or item.get('id')
            assert re.fullmatch('[a-fA-F0-9]{24}',mid)
            record.write_text(mid)
        mid=record.read_text()
        r=api.get('/api/v1/monitors/'+mid,headers=headers)
        assert r.ok and r.json()['data']['url']==target
        p.goto('/login')
        p.locator('input[name=email]').fill(email)
        p.locator('input[name=password]').fill(password)
        p.locator('button[type=submit]').click()
        p.wait_for_url(origin+'/dashboard')
        p.goto('/uptime/'+mid+'/')
        expect(p.get_by_text('Health API',exact=True).first).to_be_visible()
        expect(p.locator('body')).to_contain_text(re.compile(r'Total checks:\s*[1-9]'),timeout=110000)
        expect(p.locator('body')).to_contain_text(re.compile(r'\d+\s*ms'))
        p.goto('/uptime')
        row=p.get_by_role('row').filter(has_text='Health API')
        expect(row).to_contain_text('100.00%')
        expect(row.get_by_text('Up',exact=True)).to_be_visible()
    except Exception:
        print('Checkmate lines:',[x.lineno for x in traceback.extract_tb(sys.exc_info()[2])])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,pre')],animations='disabled')
        raise AssertionError('Checkmate lifecycle failed') from None
