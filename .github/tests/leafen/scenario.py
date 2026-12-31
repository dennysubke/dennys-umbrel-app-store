import sys
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import expect


def verify(p, phase, fixture, version):
    step = 'setup status'
    try:
        pw = sys.stdin.readline().strip() + 'Ax2!'
        code = sys.stdin.readline().strip()
        assert len(pw) >= 36 and len(code) >= 12
        api = p.request
        base = '/api/leafen/v1'
        headers = {'Origin': p.evaluate('location.origin')}
        fresh = phase == 'install'
        status = api.get(base + '/setup/status')
        assert status.ok and status.json()['configured'] == (not fresh)

        def post(path, data):
            response = api.post(base + path, headers=headers, data=data)
            if not response.ok:
                print('HTTP', response.status)
                raise AssertionError('request failed')
            return response

        credentials = dict(requestId=str(uuid4()), email='avery@example.com', password=pw)
        if fresh:
            step = 'language and owner screen'
            language = p.get_by_test_id('first-run-language')
            form = p.get_by_test_id('instance-setup')
            expect(language.or_(form).first).to_be_visible()
            if language.is_visible():
                language.locator('button[type=submit]').click()
            expect(form).to_be_visible()
            step = 'owner claim'
            session = post('/setup/claim', dict(credentials, name='Avery', passwordConfirm=pw,
                                                language='en', setupCode=code))
            assert session.status == 201
        else:
            step = 'fresh sign in'
            session = post('/auth/login', credentials)
        token = session.json()['token']
        assert token
        headers['Authorization'] = 'Bearer ' + token
        marker = fixture / 'page-id'
        text = 'The ferry leaves at noon.'
        if fresh:
            step = 'create workspace'
            ws = post('/workspaces', dict(requestId=str(uuid4()), name='Field Notes', skipDefaultPages=True)).json()
            step = 'create page'
            page = post('/pages', dict(requestId=str(uuid4()), workspaceId=ws.get('workspace', ws)['id'],
                                       title='Observations')).json()
            pid = page['page']['id']
            marker.write_text(pid)
            step = 'save paragraph'
            block = dict(id=str(uuid4()), parentId=None, position='a0000', type='paragraph', content={'rich':[{'text':text}]})
            post('/pages/' + pid + '/content-graph/mutations', dict(mutationId=str(uuid4()),
                 operations=[dict(kind='upsertBlock', block=block)]))
        step = 'read private page'
        path = base + '/pages/' + marker.read_text() + '/content-graph?text=blocks'
        content = api.get(path, headers=headers)
        print('graph status', content.status)
        assert content.ok and text in content.text()
        denied = api.get(path, headers={'Authorization':'Bearer invalid'})
        assert denied.status in (401, 403, 404) and text not in denied.text()
        print(phase, 'verified private paragraph and access control')
    except Exception as exc:
        print(phase, step, type(exc).__name__, 'failed at', exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png', mask=[p.locator('input,textarea,pre,code,canvas,svg,img,[role=alert]')])
        raise AssertionError('Leafen check failed') from None
