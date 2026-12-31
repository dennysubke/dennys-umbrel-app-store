import sys,time
from pathlib import Path
from playwright.sync_api import Error,expect


def until(check,timeout=45):
    end=time.monotonic()+timeout
    while True:
        try:
            if check():
                return
        except Error:
            pass
        if time.monotonic()>=end:
            raise AssertionError('condition timed out')
        time.sleep(0.5)


def verify(p,phase,fixture,version):
    step='setup'
    try:
        pw=sys.stdin.readline().strip()
        assert len(pw)>=32
        api=p.request
        if phase=='install':
            p.locator('#setup-username').fill('editor')
            p.locator('#setup-password').fill(pw)
            p.locator('#setup-password2').fill(pw)
            p.get_by_role('button',name='Continue',exact=True).click()
            expect(p.locator('#setup-primary-url')).to_have_value(p.evaluate('location.origin'))
            p.get_by_label('Path',exact=True).fill('/notes')
            p.get_by_role('button',name='Finish setup').click()
            step='router swap'
            until(lambda: api.get('/.dashboard',max_redirects=0,timeout=3000).status==200)
        step='sign in'
        p.goto('/.dashboard')
        p.get_by_label('Username',exact=True).fill('editor')
        p.get_by_label('Password',exact=True).fill(pw)
        p.get_by_role('button',name='Sign in',exact=True).click()
        expect(p.locator('.sb-space-list')).to_contain_text('Notes')
        assert api.get('/.setup/').status==404
        step='editor'
        p.goto('/notes/Trailbook')
        ed=p.locator('#sb-editor .cm-content')
        ed.wait_for()
        expect(p.locator('#sb-current-page input.sb-input')).to_have_value('Trailbook')
        expect(ed).to_be_editable()
        text='Meet at the old bridge before dawn.'
        if phase=='install':
            ed.click()
            expect(ed).to_be_focused()
            p.keyboard.insert_text(text)
        expect(ed).to_contain_text(text)
        step='stored markdown'
        def stored():
            response=api.get('/notes/.fs/Trailbook.md',timeout=3000)
            return response.ok and response.text().strip()==text
        until(stored)
        print(phase,'verified dashboard login, editor and stored Markdown')
    except Exception as exc:
        print(phase,step,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code,[role=alert]')])
        raise AssertionError('SilverBullet browser check failed') from None
