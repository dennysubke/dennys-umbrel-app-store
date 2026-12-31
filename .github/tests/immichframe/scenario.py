import json,sys,time

def setup(p,phase,password,record):
    uid,key=record
    path='/api/Admin/Settings'
    req=p.request
    assert req.get(path).status in (401,403)
    headers={'Authorization':'Bearer '+password}
    version=req.get('/api/Config/Version').text().strip('"')
    if version.replace('.','').isdigit():print('assembly',version)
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

def capture(p,mode,shot):
    pw=sys.stdin.readline().strip()
    record=json.loads(sys.stdin.readline())
    p.goto('/admin')
    p.locator('input[type=password]').fill(pw)
    p.get_by_role('button',name='Sign in').click()
    p.get_by_text('Display',exact=True).first.wait_for()
    shot('display')
    p.get_by_text('Display',exact=True).first.click()
    clock=p.get_by_text('Clock & Metadata',exact=True).first
    clock.click()
    p.wait_for_function('document.getAnimations().every(a=>a.playState!=="running" || a.effect.getTiming().iterations===Infinity)',timeout=5000)
    shot('clock')
    setup(p,'install',pw,record)
    p.goto('/')
    p.wait_for_function('Array.from(document.images).some(i=>i.naturalWidth>950)||Array.from(document.querySelectorAll("*")).some(i=>getComputedStyle(i).backgroundImage.includes("/Image")||getComputedStyle(i).backgroundImage.includes("blob:"))',timeout=40000)
    p.wait_for_timeout(2400)
    shot('coast')
