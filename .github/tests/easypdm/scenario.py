from pathlib import Path
import sys
from uuid import UUID
from playwright.sync_api import expect


def check_item(row,project,item):
    assert row['projectId']==project and row['id']==item
    assert row['fileName']=='Roller bracket' and row['itemType']=='assembly'


def verify(p,phase,fixture,version):
    password=sys.stdin.readline().strip()
    assert len(password)>=8
    try:
        def api(method,path,body=None):
            r=p.request.fetch('/api/'+path,method=method,data=body,max_redirects=0)
            print(method,path,r.status)
            assert r.ok
            return r.json()
        assert p.request.get('/api/projects',max_redirects=0).status==401
        p.locator('#login-username').fill('admin')
        p.locator('#login-password').fill(password)
        with p.expect_response(lambda r:r.url.endswith('/api/auth/login') and r.request.method=='POST') as logged:
            p.locator('form button[type=submit]').click()
        assert logged.value.ok
        session,=[c for c in p.context.cookies() if c['name']=='pdm_session']
        if not (session['secure'] and session['httpOnly']):
            raise AssertionError('Expected secure HTTP-only session')
        expect(p.locator('#login-password')).to_be_hidden()
        me=api('GET','auth/me')
        assert me['role']=='admin' and me['defaultPassword'] is False
        state=fixture/'pdm-ids'
        if phase=='install':
            project=api('POST','projects',dict(name='Harbor conveyor'))['id']
            item=api('POST',f'projects/{project}/nodes',dict(name='Roller bracket',itemType='assembly',parentId=None,properties=None))['id']
            state.write_text(str(UUID(project))+' '+str(UUID(item)))
        project,item=state.read_text().split()
        row,=[r for r in api('GET','projects') if r['id']==project]
        assert row['name']=='Harbor conveyor' and row['itemCount']==1
        check_item(api('GET','items/'+item),project,item)
        assert p.request.post('/api/auth/logout').ok
        assert p.request.get('/api/projects',max_redirects=0).status==401
        print(phase,'validated browser login, project, assembly and session logout')
    except Exception as exc:
        import traceback
        print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,[role=alert],canvas')])
        raise AssertionError('EasyPDM check failed') from None
