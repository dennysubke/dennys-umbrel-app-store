from urllib.parse import unquote
from playwright.sync_api import expect
import re, secrets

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

def capture(p,mode,shot):
    password='Az!9'+secrets.token_hex(16)
    ledger(p,True,password)
    p.context.clear_cookies()
    details=ledger(p,False,password)
    def snap(name):
        p.mouse.move(10,310)
        p.wait_for_load_state('networkidle',timeout=12000)
        shot(name)
    snap('accounts')
    details.click()
    update=p.locator('[data-slot="page-header"]').get_by_role('button',name='Update balance',exact=True)
    update.wait_for()
    snap('balance')
    update.click()
    expect(p.locator('#balance-amount')).to_have_value('8100.00')
    snap('entry')
    p.goto('/dashboard')
    p.get_by_text('Dashboard',exact=True).first.wait_for()
    snap('dashboard')
