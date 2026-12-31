import re, sys, traceback
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect

def verify(p,phase,fixture,version):
    try:
        password=sys.stdin.readline().strip()
        token=sys.stdin.readline().strip()
        headers={'X-Requested-With':'XMLHttpRequest','Origin':'https://'+urlsplit(p.url).netloc}
        title='Alpine notebook'
        target='https://alpine.invalid/notes'
        if phase=='install':
            p.locator('#setup-token').wait_for()
            response=p.request.post('/api/auth/setup',headers={**headers,'X-Setup-Token':token},data=dict(method='builtin',username='editor',password=password))
            assert response.ok and response.json()['success']
            link=dict(name=title,url=target,enabled=True,icon=dict(type='lucide',name='book'),open_mode='new_tab',health_check=False,proxy=False)
            saved=p.request.post('/api/apps',headers=headers,data=link)
            assert saved.ok
            p.reload()
        else:
            p.locator('#username').fill('editor')
            p.locator('#password').fill(password)
            p.locator('button[type=submit]').click()
        p.get_by_text(title,exact=True).filter(visible=True).first.wait_for()
        apps=p.request.get('/api/apps')
        assert apps.ok and any(a['name']==title and a['url']==target and a['open_mode']=='new_tab' and not a.get('proxy') for a in apps.json())
        p.keyboard.press('Control+k')
        field=p.get_by_placeholder('Search apps and commands...',exact=True)
        field.fill('Alpine')
        expect(p.get_by_role('dialog').get_by_text(re.compile(r'^Alpine notebook\s*↗$')).first).to_be_visible()
        p.context.route('https://alpine.invalid/**',lambda route:route.fulfill(status=200,content_type='text/plain',body='Local link fixture'))
        with p.expect_popup() as popup:
            field.press('Enter')
        expect(popup.value).to_have_url(target)
        popup.value.close()
    except Exception:
        print('Muximux lines:',[x.lineno for x in traceback.extract_tb(sys.exc_info()[2])])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,pre')],animations='disabled')
        raise AssertionError('Muximux lifecycle failed') from None
