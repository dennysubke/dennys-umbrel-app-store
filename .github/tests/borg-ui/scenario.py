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

def exercise(page,phase,fixture,version):
    import sys
    password='Tb9!'+sys.stdin.readline().strip()
    initial=sys.stdin.readline().strip()
    path,archive,number,job=begin(page,initial if phase=='install' else None,password)
    page.goto('/repositories')
    page.locator('main').get_by_text('Field Notes',exact=True).first.wait_for(state='visible',timeout=30000)
    marker=fixture/'archive.json'
    if phase=='install':
        marker.write_text(json.dumps([number,archive]))
    else:
        number,saved=json.loads(marker.read_text())
        assert saved==archive
        job('restore',dict(repository=path,archive=archive,paths=['local/files'],destination='/backups/recovery',repository_id=number,destination_type='local'))

def verify(p,phase,fixture,version):
    import traceback,sys
    from pathlib import Path
    try:
        exercise(p,phase,fixture,version)
    except Exception:
        print('Borg UI lines:',[x.lineno for x in traceback.extract_tb(sys.exc_info()[2])])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,pre')],animations='disabled')
        raise AssertionError('Borg UI lifecycle failed') from None
