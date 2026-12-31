import sys
from pathlib import Path
from datetime import date,timedelta
from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    api=page.request
    secret=sys.stdin.readline().strip()
    code=sys.stdin.readline().strip()
    assert len(secret)>20 and 16<=len(code)<=200
    headers={'X-Nexdiary-Client':'tab-umbreldiarya'}
    text='The last ferry crossed at sunset.'
    try:
        assert api.get('/api/health').json()['version']==version
        assert api.get('/api/setup').json()['needs_setup']==(phase=='install')
        if phase=='install':
            answer=api.post('/api/setup',headers=headers,data=dict(name='robin',display_name='Robin',email='',password=secret,password_confirm=secret,code=code,language='en'))
        else:
            answer=api.post('/api/auth/login',headers=headers,data=dict(name='robin',password=secret,remember=False))
        assert answer.ok and not answer.json().get('second_factor_setup_required')
        assert any(c['secure'] and c['httpOnly'] and c['name'].endswith('_denny_nexdiary') for c in page.context.cookies())
        stamp=fixture/'entry-date'
        if phase=='install':
            today=date.fromisoformat(api.get('/api/today',headers=headers).json()['date'])
            stamp.write_text(str(today-timedelta(days=6)))
            response=api.put('/api/days/'+stamp.read_text(),headers=headers,data=dict(title='Last crossing',text=text))
            assert response.ok
        page.goto('/tag/'+stamp.read_text())
        expect(page.get_by_text(text,exact=True).first).to_be_visible()
        assert api.post('/api/auth/logout',headers=headers,data={}).ok
        assert api.get('/api/today',headers=headers).status in (401,403)
    except Exception as exc:
        print(phase,type(exc).__name__,exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,code,pre,canvas,svg')])
        raise AssertionError('Diary check failed') from None
