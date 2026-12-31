import sys,time,traceback
from pathlib import Path

def poll(api,path,headers,ready):
    end=time.monotonic()+70
    while time.monotonic()<end:
        response=api.get(path,headers=headers)
        if response.ok:
            data=response.json()
            if ready(data):return data
        elif response.status!=404:
            raise AssertionError('unexpected status '+str(response.status))
        time.sleep(1)
    raise AssertionError('Dagu readiness timeout')

def completed(payload):
    result=payload['dagRunDetails']
    assert result['status'] not in (2,3)
    return result['status']==4 or result.get('statusLabel')=='succeeded'

def verify(p,phase,fixture,version):
    try:
        password='Qz7!'+sys.stdin.readline().strip()
        api=p.request
        assert api.get('/api/v1/health').json()['version'].removeprefix('v')==version
        p.locator('#username').fill('planner')
        p.locator('#password').fill(password)
        if phase=='install':p.locator('#confirmPassword').fill(password)
        p.locator('button[type=submit]').click()
        p.wait_for_function("Boolean(localStorage.getItem('dagu_auth_token'))")
        headers={'Authorization':'Bearer '+p.evaluate("localStorage.getItem('dagu_auth_token')")}
        name='packing-list'
        dag='/api/v1/dags/'+name+'.yaml'
        suffix='?remoteNode=local'
        marker=fixture/'run-id'
        poll(api,dag+suffix,headers,lambda d:bool(d))
        if phase=='install':
            response=api.post(dag+'/start'+suffix,headers=headers,data={})
            assert response.ok
            run=response.json()['dagRunId']
            assert run
            marker.write_text(run)
        run=marker.read_text()
        result=poll(api,'/api/v1/dag-runs/'+name+'/'+run+suffix,headers,completed)['dagRunDetails']
        assert result['dagRunId']==run and result['name']==name
        p.goto('/dag-runs?name='+name)
        p.get_by_role('row').filter(has_text=name).first.get_by_text(run,exact=True).click()
        p.get_by_role('dialog',name='Workflow',exact=True).wait_for()
    except Exception:
        print('Dagu lines:',[x.lineno for x in traceback.extract_tb(sys.exc_info()[2])])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,pre')],animations='disabled')
        raise AssertionError('Dagu lifecycle failed') from None
