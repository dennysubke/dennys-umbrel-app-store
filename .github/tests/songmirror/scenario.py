import re,secrets,time
from playwright.sync_api import expect

import os

def capture(p,mode,shot):
    owner=os.environ["SONGMIRROR_AUTH_PASSWORD"]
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
    p.locator('input[name=username]').fill('owner')
    p.locator('input[name=password]').fill(owner)
    p.get_by_role('button',name='Sign in',exact=True).click()
    p.locator('input[name=password]').wait_for(state='hidden')
    try:create(p,os.environ['DETECTOR_IP'],password)
    except Exception as e:print('check',type(e).__name__,e.__traceback__.tb_next.tb_lineno)
    for path,name in [('/playlists/create/history','history'),('/playlists','library'),('/playlists/create','new'),('/sync','sync')]:
        p.goto(path);p.locator('h1:visible,nav:visible').first.wait_for(timeout=15000)
        try:p.get_by_role('button',name='Skip tour',exact=True).first.click(timeout=3000)
        except Exception:pass
        try:p.wait_for_load_state('networkidle',timeout=4500)
        except Exception:pass
        shot(name)

def request(p,method,path,data=None):
    r=p.request.fetch(path,method=method,headers={'X-SongMirror-Request':'1'},data=data)
    print(method,path.split('/')[-1] if path.endswith(('match','create','connect','text')) else 'state',r.status)
    assert r.ok
    return r.json()

def create(p,host,password):
    res=request(p,'POST','/api/accounts/subsonic/connect',{'SUBSONIC_URL':'http://'+host+':4533','SUBSONIC_USER':'studio','SUBSONIC_PASSWORD':password})
    assert res['state']=='connected'
    rec=request(p,'POST','/api/imports/text',{'text':'Paper Coast - After Rain\nPaper Coast - Blue Comet\nPaper Coast - First Light','destination_account':'subsonic','name':'Coastal Drive'})
    assert rec['total_tracks']==3
    path='/api/imports/'+rec['id']
    for action,state in [('match','ready'),('create','done')]:
        request(p,'POST',path+'/'+action)
        for i in range(40):
            job=request(p,'GET',path)['job']
            if job['status'] in (state,'failed'):break
            time.sleep(1)
        print(action,job['status'],job['matched_tracks'],job['tracks_added'])
        assert job['status']==state and job['matched_tracks']==3
    assert job['tracks_added']==3
