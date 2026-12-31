import sys
from pathlib import Path
import re,secrets,time
from playwright.sync_api import expect

def connect(p,phase):
    nd='http://127.0.0.1:14533'
    password=sys.stdin.readline().strip()
    assert password
    r=p.request.post(nd+('/auth/createAdmin' if phase=='install' else '/auth/login'),data={'username':'studio','password':password})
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
    expect(p.get_by_text('A new version has been installed (1.17.0)',exact=True)).to_be_visible(timeout=30000)
    dismiss.click(timeout=30000)
    dismiss.wait_for(state='hidden')
    p.get_by_text('Server added successfully',exact=True).first.wait_for(state='hidden')
    return next(v['id'] for v in r.json() if v['name']=='After Rain')

def verify(p,phase,fixture,version):
    try:
        origin=p.evaluate('location.origin')
        p.context.grant_permissions(['local-network-access'],origin=origin)
        p.route('**/*',lambda r:r.continue_() if r.request.url.startswith((origin+'/', 'http://127.0.0.1:14533/')) else r.abort())
        p.reload()
        assert p.evaluate('window.ANALYTICS_DISABLED')=='true'
        key=connect(p,phase)
        p.goto('/#/library/songs')
        p.get_by_text('Cedar House',exact=True).filter(visible=True).first.wait_for()
        p.evaluate('Promise.all(Array.from(document.images).map(i=>i.decode().catch(()=>null)))')
        p.goto('/#/library/albums/'+key)
        p.get_by_text('After Rain',exact=True).filter(visible=True).first.wait_for()
        p.wait_for_function('Array.from(document.images).some(i=>i.naturalWidth>80)')
        p.get_by_text(re.compile('More from this Artist',re.I)).filter(visible=True).first.wait_for(timeout=20000)
        play=p.locator('button:visible').filter(has=p.locator('span').filter(has_text=re.compile('^Play$',re.I))).first
        play.click(timeout=12000)
        p.mouse.move(8,8)
        p.wait_for_function(r'()=>/\b0:0[2-9]\b/.test(document.body.innerText)',timeout=20000)
        print(phase,'playing silent FLAC from indexed library')
    except Exception as exc:
        print(phase,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,[role=alert]')])
        raise AssertionError('Feishin browser check failed') from None
