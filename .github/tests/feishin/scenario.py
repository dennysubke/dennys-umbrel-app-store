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
    dismiss=p.get_by_role('button',name='Dismiss',exact=True)
    dismiss.click(timeout=30000)
    dismiss.wait_for(state='hidden')
    p.get_by_text('Server added successfully',exact=True).first.wait_for(state='hidden')
    return next(v['id'] for v in r.json() if v['name']=='After Rain')

def capture(p,mode,shot):
    key=connect(p,shot)
    p.goto('/#/library/songs')
    p.get_by_text('Cedar House',exact=True).filter(visible=True).first.wait_for()
    p.evaluate('Promise.all(Array.from(document.images).map(i=>i.decode().catch(()=>null)))')
    shot('songs')
    p.goto('/#/library/albums/'+key)
    p.get_by_text('After Rain',exact=True).filter(visible=True).first.wait_for()
    p.wait_for_function('Array.from(document.images).some(i=>i.naturalWidth>80)')
    shot('record')
    try:
        p.get_by_text(re.compile('More from this Artist',re.I)).filter(visible=True).first.wait_for(timeout=20000)
        play=p.locator('button:visible').filter(has=p.locator('span').filter(has_text=re.compile('^Play$',re.I))).first
        play.click(timeout=12000)
        p.mouse.move(8,8)
        p.wait_for_function(r'()=>/\b0:0[2-9]\b/.test(document.body.innerText)',timeout=20000)
        shot('playing')
    except Exception:
        print('Play matches',p.locator('button:visible').filter(has_text=re.compile('^Play$',re.I)).count())
        print('Times',re.findall(r'\b\d:\d\d\b',p.locator('body').inner_text())[:8]);shot('player-state')
