import os
from browser import launch, sync_playwright
from playwright.sync_api import expect
from datetime import date, timedelta


def invoice(customer,day,i):
    return dict(customer_id=customer, issue_date=day.isoformat(), due_date=(day+timedelta(days=21)).isoformat(),items=[dict(description='Letterpress invitations',quantity=100+i*25,unit_price=4),dict(description='Copper foil stamping',quantity=1,unit_price=180+i*30)])


def capture(page):
    origin='http://127.0.0.1:6951'
    page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    page.goto(origin+'/')
    page.locator('input[autocomplete=username]:visible').fill('admin')
    page.locator('input[type=password]:visible').fill(os.environ['ADMIN_PASS'])
    with page.expect_response(lambda r:r.url.endswith('/api/v1/auth/login') and r.request.method=='POST') as logged:
        page.get_by_role('button',name='Sign in',exact=True).click()
    assert logged.value.ok
    expect(page.locator('input[type=password]:visible')).to_have_count(0)
    session = logged.value.json()['data']['token']
    assert session
    def call(method,path,body=None):
        r=page.context.request.fetch(origin+'/api/v1/'+path,method=method,headers={'Origin':origin, 'Authorization':'Bearer '+session},data=body,max_redirects=0)
        assert r.ok,(method,path,r.status)
        return r.json().get('data')
    assert call('GET','auth/me')
    call('PUT','settings',dict(company_name='Copper Finch Press',onboarding_completed='true',company_country='US'))
    for i,name in enumerate(['Poppy Hill Books','Brass Lantern Studio','Juneberry Gardens','Fieldwork Editions','Oak Lane Bakery','Moonrise Paper Co']):
        client=call('POST','customers',dict(name=name,city=['Salem','Eugene','Portland','Corvallis','Bend','Astoria'][i],country='US'))
        draft=call('POST','invoices',invoice(client['id'],date.today()-timedelta(days=i*3),i))
        if i==0: first=client['id']
    for n,path,marker in [('invoices','invoices/all','Poppy Hill Books'),('customer','customers/'+first,'Poppy Hill Books'),('edit','invoices/'+draft['id']+'/edit','Letterpress invitations')]:
        page.goto(origin+'/'+path)
        page.locator('body').wait_for()
        page.wait_for_function("s => document.body.innerText.includes(s) || Array.from(document.querySelectorAll('input,textarea')).some(e=>e.value.includes(s))",arg=marker,timeout=30000)
        page.evaluate('document.fonts.ready')
        assert not page.locator('input[type=password]:visible').count()
        page.mouse.move(1,1)
        page.screenshot(path='screens/'+n+'.png',animations='disabled')


if __name__=='__main__':
    with sync_playwright() as pw:
        b=launch(pw)
        capture(b.new_page(locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2))
        b.close()
