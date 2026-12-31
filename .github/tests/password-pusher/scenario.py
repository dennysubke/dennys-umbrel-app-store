import re,sys,traceback
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect

def first(p,code,pw):
    p.locator('#user_boot_code').fill(code)
    p.locator('#user_email').fill('editor@example.org')
    p.locator('#user_password').fill(pw)
    p.get_by_role('button',name='Create Admin Account').click()
    p.wait_for_url(re.compile(r'/admin(?:[/?#]|$)'),timeout=45000)

def verify(p,phase,fixture,version):
    pw='Pe!8'+sys.stdin.readline().strip()
    code=sys.stdin.readline().strip()
    assert len(pw)>32
    try:
        if phase=='install':
            assert re.fullmatch('[a-f0-9]{32}',code)
            first(p,code,pw)
        else:
            p.goto('/users/sign_in')
            p.locator('#user_email').fill('editor@example.org')
            p.locator('#user_password').fill(pw)
            p.locator('form:has(#user_password) button[type=submit]').click()
            p.wait_for_url(lambda u:'/sign_in' not in u)
        assert any(c['name']=='_PasswordPusher_session' and c['secure'] and c['httpOnly'] for c in p.context.cookies())
        print(phase,'signed in')
        marker='A blue notebook on the workshop table'
        if phase=='install':
            p.goto('/p/new?tab=text')
            p.locator('textarea#push_payload').fill(marker)
            p.get_by_role('button',name='Push It!').first.click()
            p.wait_for_url(re.compile(r'/p/[a-zA-Z0-9_-]+/preview'))
        p.goto('/p')
        preview=p.locator('a[title="Preview"][href*="/preview"]').first
        expect(preview).to_be_visible()
        path=urlsplit(preview.get_attribute('href')).path
        assert re.fullmatch(r'/p/[a-zA-Z0-9_-]+/preview',path)
        p.goto(path.removesuffix('/preview')+'/r')
        p.get_by_role('link',name='Click Here to Proceed').click()
        expect(p.locator('#push_payload pre').first).to_have_text(marker)
        print(phase,'message recovered')
    except Exception as exc:
        print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code,[role=alert],.alert,a,canvas,svg,table,#push_payload,.input-group,.modal,.card-body')])
        raise AssertionError('Private message check failed') from None
