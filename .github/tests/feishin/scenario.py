import re,secrets,time
from playwright.sync_api import expect

def connect(p,shot):
    nd='http://127.0.0.1:14533'
    password=secrets.token_urlsafe(24)
    r=p.request.post(nd+'/auth/createAdmin',data={'username':'studio','password':password})
    assert r.ok,r.status
    headers={'x-nd-authorization':'Bearer '+r.json()['token']}
    for i in range(45):
        r=p.request.get(nd+'/api/album?_start=0&_end=50',headers=headers)
        if r.ok and len(r.json())==12:break
        time.sleep(1)
    else:raise AssertionError(('album scan',r.status))
    print('12 albums indexed')
    p.get_by_label(re.compile('^Server Name',re.I)).first.fill('Studio')
    p.get_by_label(re.compile('^URL',re.I)).first.fill(nd)
    p.get_by_label(re.compile('^Username',re.I)).first.fill('studio')
    p.locator('input[type=password]').first.fill(password)
    p.locator('button[type=submit]:visible').first.click()
    p.locator('input[type=password]').first.wait_for(state='hidden',timeout=25000)

def capture(p,mode,shot):
    connect(p,shot)
    for tab in ['albums','songs']:
        p.evaluate('(x)=>location.hash="/library/"+x',tab)
        p.get_by_text('After Rain',exact=True).first.wait_for(timeout=25000)
        if tab=='albums':p.wait_for_function('Array.from(document.images).filter(i=>i.naturalWidth>80).length>=4')
        shot(tab)
        if tab=='albums':
            p.get_by_text('After Rain',exact=True).first.click()
            try:
                p.wait_for_url('**/albums/*',timeout=8000)
                p.get_by_text('Paper Coast',exact=True).first.wait_for();shot('record')
            except Exception:shot('album-selection')
