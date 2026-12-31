from urllib.parse import unquote
from playwright.sync_api import expect
import re, sys
from pathlib import Path
from urllib.parse import urlsplit

def ledger(p, fresh, password):
    p.goto('/register' if fresh else '/login')
    if fresh:
        p.locator('input[name=name]').fill('Robin Lake')
        p.locator('input[name=password_confirmation]').fill(password)
    p.locator('input[name=email]').fill('robin@example.org')
    p.locator('input[name=password]').fill(password)
    p.locator('[data-test=register-user-button]' if fresh else '[data-test=login-button]').click()
    p.wait_for_url(re.compile(r'/(onboarding|dashboard)(/|[?#]|$)'),timeout=35000)
    def send(method,path,data):
        xsrf=next(c['value'] for c in p.context.cookies() if c['name']=='XSRF-TOKEN')
        r=p.request.fetch(path,method=method,headers={'Accept':'application/json','X-XSRF-TOKEN':unquote(xsrf),'Referer':p.url},data=data,max_redirects=0)
        print(method,path,r.status)
        assert r.status in (200,201,204,302,303)
        return r
    if fresh:
        send('PATCH','/onboarding/currency',{'currency_code':'USD'})
        send('POST','/onboarding/complete',{})
        for name,kind,value in [('Harbor checking','checking',352075),('Cabin fund','savings',810000),('Rainy days','savings',425050),('Pocket change','others',6240)]:
            r=send('POST','/settings/accounts',dict(name=name,type=kind,currency_code='USD',balance=value))
            assert r.status==201 and r.json()['name']==name
    p.goto('/accounts')
    expect(p.get_by_text('Cabin fund',exact=True).first).to_be_visible(timeout=20000)
    details=p.get_by_text('Details →',exact=True).first
    details.wait_for()
    return details

def verify(p,phase,fixture,version):
    password='Az!9'+sys.stdin.readline().strip()
    assert len(password)>32
    try:
        origin='https://'+urlsplit(p.url).netloc+'/'
        p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin) else r.abort())
        assert p.request.get('/up',max_redirects=0).status==200
        details=ledger(p,phase=='install',password)
        details.click()
        update=p.locator('[data-slot="page-header"]').get_by_role('button',name='Update balance',exact=True)
        update.click()
        expect(p.locator('#balance-amount')).to_have_value('8100.00')
        p.goto('/dashboard')
        expect(p.get_by_text('Net Worth Evolution',exact=True).first).to_be_visible()
        expect(p.locator('body')).to_contain_text('15,933.65')
        print(phase,'verified account details and net worth in USD')
    except Exception as exc:
        import traceback
        print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,[role=alert],canvas')])
        raise AssertionError('Whisper Money check failed') from None
