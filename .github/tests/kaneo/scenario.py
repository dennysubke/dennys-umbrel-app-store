import re,sys,time
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(p,phase,fixture,version):
    step='configuration'
    try:
        origin=p.evaluate('location.origin')
        api=p.request
        conf=api.get('/api/config').json()
        assert conf['disableRegistration'] and not conf['hasGuestAccess']
        def post(path,data):
            r=api.post('/api/auth/'+path,headers={'Origin':origin},data=data)
            if not r.ok:
                raise AssertionError(r.status)
            return r.json()
        user={'email':'board@example.com','password':sys.stdin.readline().strip()+'Ax3!'}
        assert len(user['password'])>32
        step='authentication'
        state=fixture/'board-path'
        title='Confirm exhibition dates'
        live=set()
        def track(ws):
            path=urlsplit(ws.url).path
            if path.startswith('/api/ws/'):
                ws.on('framesent',lambda msg: live.add(path) if msg=='{"type":"ping"}' else None)
                ws.on('close',lambda *_: live.discard(path))
        p.on('websocket',track)
        if phase=='install':
            post('sign-up/email',dict(user,name='Jamie Lane'))
            step='workspace'
            wid=post('organization/create',{'name':'Studio','slug':'studio-notes'})['id']
            post('organization/set-active',{'organizationId':wid})
            p.goto('/dashboard/workspace/'+wid)
            step='project'
            p.get_by_role('link',name='All projects',exact=True).click()
            p.wait_for_url('**/projects')
            p.get_by_role('button',name='Create project',exact=True).first.click()
            p.get_by_placeholder('Project name',exact=True).fill('Gallery')
            p.get_by_role('button',name='Create Project',exact=True).click()
            p.wait_for_url(re.compile('/project/[^/]+/board$'))
            state.write_text(urlsplit(p.url).path)
            step='create task'
            p.get_by_title('Add task',exact=True).first.click()
            field=p.get_by_placeholder('Task title',exact=True)
            field.fill(title)
            p.get_by_role('button',name='Create Task',exact=True).click()
            expect(field).to_be_hidden()
        else:
            post('sign-in/email',user)
            p.goto(state.read_text())
        step='board'
        expect(p.get_by_text(title,exact=True).first).to_be_visible()
        step='live project connection'
        path='/api/ws/'+state.read_text().split('/')[-2]
        end=time.monotonic()+50
        while path not in live and time.monotonic()<end:
            p.wait_for_timeout(250)
        assert path in live
        post('sign-out',{})
        assert not api.get('/api/auth/get-session').json()
        print(phase,'verified task, board connection and logout')
    except Exception as exc:
        print(phase,step,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code,[role=alert]')])
        raise AssertionError('Kaneo browser check failed') from None
