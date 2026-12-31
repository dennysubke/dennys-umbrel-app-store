import secrets,sys,time
from pathlib import Path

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

def verify(p,phase,fixture,version):
    owner=sys.stdin.readline().strip()
    host=sys.stdin.readline().strip()
    try:
        if phase=='install':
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
        assert p.request.get('/api/imports').status==401
        p.locator('input[name=username]').fill('owner')
        p.locator('input[name=password]').fill(owner)
        p.get_by_role('button',name='Sign in',exact=True).click()
        p.locator('input[name=password]').wait_for(state='hidden')
        if phase=='install':create(p,host,password)
        jobs=request(p,'GET','/api/imports')['jobs']
        assert len(jobs)==1 and jobs[0]['status']=='done'
        assert jobs[0]['tracks_added']==jobs[0]['matched_tracks']==3
        for path in ['/playlists/create/history','/playlists']:
            p.goto(path)
            p.get_by_text('Coastal Drive',exact=True).filter(visible=True).first.wait_for(timeout=20000)
        assert p.request.post('/api/auth/logout',headers={'X-SongMirror-Request':'1'}).ok
        assert p.request.get('/api/imports').status==401
        print(phase,'verified three matched tracks, playlist, history and logout')
    except Exception as exc:
        print(phase,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,[role=alert]')])
        raise AssertionError('SongMirror browser check failed') from None
