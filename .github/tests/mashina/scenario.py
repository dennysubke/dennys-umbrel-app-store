import sys,uuid
from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    origin=page.evaluate('location.origin')
    url=origin+'/api/v1'
    api=page.context.request
    code=sys.stdin.readline().strip()
    password=sys.stdin.readline().strip()
    assert len(code)>=16 and len(password)>=16
    setup=phase=='install'
    assert api.get(url+'/setup').json()['required']==setup
    payload={'username':'owner','password':password,'locale':'en'}
    if setup: payload['bootstrap_token']=code
    headers={'Origin':origin}
    res=api.post(url+('/setup' if setup else '/login'),data=payload,headers=headers,max_redirects=0)
    assert res.ok,res.status
    headers['X-CSRF-Token']=res.json()['csrf']
    name='Alpine Wagon'
    if setup:
        data={'name':name,'purchase_odometer_known':False,'initial_reading':{'occurred_at':'2025-01-01','odometer':'84520'}}
        entry={'operation_id':str(uuid.uuid4()),'entity':'vehicle','action':'create','id':str(uuid.uuid4()),'data':data}
        saved=api.post(url+'/mutate',headers=headers,data=entry,max_redirects=0)
        assert saved.ok,saved.status
    assert not api.get(url+'/setup').json()['required']
    cars=api.get(url+'/state').json()['vehicles']
    assert len(cars)==1 and cars[0]['name']==name and cars[0]['current_odometer']==84520
    page.goto('/',wait_until='domcontentloaded')
    expect(page.get_by_role('heading',name=name,exact=True).first).to_be_visible()
