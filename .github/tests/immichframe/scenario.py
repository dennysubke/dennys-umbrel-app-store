import json,sys,time

def setup(p,phase,password,record,expected):
    uid,key=record
    path='/api/Admin/Settings'
    req=p.request
    assert req.get(path).status in (401,403)
    headers={'Authorization':'Bearer '+password}
    version=req.get('/api/Config/Version').text().strip('"')
    assert version==expected
    if phase=='install':
        data={'General':{'interval':90,'showClock':True,'showPhotoDate':True},'Accounts':[{'immichServerUrl':'http://immich:2283','apiKey':key,'showOnThisDayMemories':False,'showBirthdayMemories':False}]}
        result=req.put(path,headers=headers,data=data)
        print('settings status',result.status)
        assert result.ok
    result=req.get(path,headers=headers)
    assert result.ok and 'no-store' in result.headers.get('cache-control','')
    persisted=result.json()
    valid=persisted['Accounts'][0]['apiKey']==key
    assert valid and persisted['General']['interval']==90
    for _ in range(50):
        r=req.get('/api/Asset')
        if r.ok and any(a.get('id')==uid for a in r.json()):
            photo=req.get('/api/Asset/'+uid+'/Image')
            if photo.ok and photo.headers.get('content-type','').startswith('image/') and len(photo.body())>5000:break
        time.sleep(2)
    else: raise RuntimeError('No matching photo, last list status '+str(r.status))

def verify(p,phase,fixture,version):
    from pathlib import Path
    password=sys.stdin.readline().strip()
    record=json.loads(sys.stdin.readline())
    assert password and record[0] and record[1]
    try:
        setup(p,phase,password,record,version)
        p.goto('/admin')
        p.locator('input[type=password]').fill(password)
        p.get_by_role('button',name='Sign in').click()
        p.get_by_text('Display',exact=True).first.wait_for()
        p.goto('/')
        p.wait_for_function('Array.from(document.images).some(i=>i.naturalWidth>950)||Array.from(document.querySelectorAll("*")).some(i=>getComputedStyle(i).backgroundImage.includes("/Image")||getComputedStyle(i).backgroundImage.includes("blob:"))',timeout=40000)
        p.get_by_text('07/14/2025',exact=False).first.wait_for()
    except Exception:
        Path('diagnostics').mkdir(exist_ok=True)
        if p.evaluate('location.pathname') in ('/','/admin'):
            p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code,[role=alert]')],animations='disabled')
        import traceback
        print('Scenario lines:',[f.lineno for f in traceback.extract_tb(sys.exc_info()[2]) if f.filename.endswith('scenario.py')])
        raise RuntimeError('Frame verification failed') from None
