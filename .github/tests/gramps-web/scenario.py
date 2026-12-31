import os,time,secrets
from pathlib import Path

def records():
    birth=secrets.token_hex(12)
    person={'_class':'Person','handle':secrets.token_hex(12),'gender':1,
            'primary_name':{'_class':'Name','first_name':'Alden','surname_list':[{'_class':'Surname','surname':'Orchard'}]},
            'event_ref_list':[{'_class':'EventRef','ref':birth,'role':{'_class':'EventRoleType','string':'Primary'}}],'birth_ref_index':0}
    return [person,{'_class':'Event','handle':birth,'date':{'_class':'Date','dateval':[2,10,1764,False]},'type':{'_class':'EventType','string':'Birth'}}]

def check(p,phase):
    secret=os.environ['TREE_TEST']
    owner='archivist'
    def field(name):
        selector='#'+name+' input:visible' if phase=='install' else 'input#'+name+':visible'
        return p.locator(selector)
    field('username').fill(owner)
    try:
        field('password').fill(secret)
        if phase=='install':
            field('password2').fill(secret)
            field('email').fill('archive@example.com')
            field('full_name').fill('Archive Keeper')
            if field('tree_name').is_visible():field('tree_name').fill('Family Archive')
            p.locator('md-filled-button').filter(has_text='Submit').click()
            p.locator('#start-btn').wait_for(timeout=90000)
            p.locator('#start-btn').click()
        else:
            with p.expect_response(lambda r:r.url.endswith('/api/token/') and r.request.method=='POST') as resp:
                p.locator('md-filled-button[type=submit]:visible').first.click()
            assert resp.value.ok
    except Exception:
        raise RuntimeError('Owner setup or login failed') from None
    api=p.request
    # The UI just authenticated. Do not send a second login in the same rate-limit window.
    p.wait_for_function("Boolean(localStorage.getItem('access_token'))",timeout=30000)
    headers={'Authorization':'Bearer '+p.evaluate("localStorage.getItem('access_token')")}
    def send(path,data=None):
        assert path.startswith('/api/')
        res=api.get(path,headers=headers) if data is None else api.post(path,headers=headers,data=data)
        assert res.ok,(path.split('/')[2],res.status)
        return res
    if phase=='install':
        assert send('/api/objects/',records()).status==201
    people=send('/api/people/').json()
    entry=next(o for o in people if o['primary_name']['first_name']=='Alden')
    assert entry['primary_name']['surname_list'][0]['surname']=='Orchard'
    assert entry['event_ref_list'][0]['ref']
    if phase=='restart':
        export=send('/api/exporters/ged7/file',{})
        assert export.status==202
        task=export.json()['task']['href']
        deadline=time.monotonic()+120
        while time.monotonic()<deadline:
            state=send(task).json()
            if state['state']=='SUCCESS':break
            assert state['state'] not in ('FAILURE','REVOKED')
            time.sleep(2)
        else:raise RuntimeError('Export did not finish')
        data=send(state['result_object']['url']).body()
        assert b'Orchard' in data and b'1764' in data

def verify(page,phase,fixture,version):
    try:
        check(page,phase)
    except Exception:
        print(phase,'first run:',page.locator('#password2').count(),'start:',page.locator('#start-btn').count())
        if page.locator('#username').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,md-outlined-text-field,textarea,pre,code')],timeout=4000)
        raise
