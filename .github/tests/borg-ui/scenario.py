import json, time

def begin(p, initial, password):
    api=p.request
    def login(value):
        r=api.post('/api/auth/login',form={'username':'admin','password':value})
        assert r.ok
        return {'Authorization':'Bearer '+r.json()['access_token']}
    if initial:
        changed=api.post('/api/auth/change-password',headers=login(initial),data=dict(current_password=initial,new_password=password))
        assert changed.ok
    headers=login(password)
    def call(path, data=None, params=None):
        end=time.monotonic()+70
        while True:
            r=api.fetch('/api/'+path,method='POST' if data is not None else 'GET',headers=headers,data=data,params=params)
            if r.status==409 and path.endswith('/start') and time.monotonic()<end:
                time.sleep(2);continue
            if not r.ok:
                print(path,r.status);raise AssertionError('API')
            return r.json()
    def job(kind,data):
        number=call(kind+'/start',data)['job_id']
        end=time.monotonic()+110
        while time.monotonic()<end:
            state=call(kind+'/status/'+str(number))['status']
            if state=='completed':return
            assert state not in ('failed','cancelled','error')
            time.sleep(1)
        raise AssertionError('timeout')
    path='/backups/field-notes'
    if initial:
        repo=call('repositories/',dict(name='Field Notes',path=path,encryption='none',compression='lz4',repository_type='local',source_directories=['/local/files'],exclude_patterns=[]))
        number=repo.get('repository',repo)['id']
        job('backup',dict(repository=path))
    items=call('archives/list',params=dict(repository=path))['archives']
    archives=(json.loads(items) if isinstance(items,str) else items)['archives']
    assert len(archives)==1 and archives[0]['name']
    p.goto('/login')
    p.locator('#username').fill('admin')
    p.locator('#password').fill(password)
    p.locator('button[type=submit]').click()
    p.wait_for_url('**/dashboard',timeout=30000)
    for label in ('No thanks','Not now','No thanks'):
        button=p.get_by_role('button',name=label,exact=True)
        try: button.wait_for(timeout=2500)
        except TimeoutError:continue
        button.click()
    return path,archives[0]['name'],number if initial else None,job

from playwright.sync_api import TimeoutError

def capture(p,mode,shot):
    import os,secrets
    begin(p,os.environ['INITIAL_ADMIN_PASSWORD'],'Tb9!'+secrets.token_hex(18))
    for route in ('dashboard','repositories','activity'):
        p.goto('/'+route)
        p.locator('main').wait_for(timeout=15000)
        p.wait_for_function("document.querySelector('main').innerText.length>70")
        p.wait_for_load_state('networkidle',timeout=15000)
        for label in ('Got it','No thanks','Not now','Got it'):
            b=p.get_by_role('button',name=label,exact=True)
            if b.is_visible():
                b.click();b.wait_for(state='hidden')
        p.get_by_text('Announcement',exact=True).first.wait_for(state='hidden',timeout=4000)
        shot(route)
