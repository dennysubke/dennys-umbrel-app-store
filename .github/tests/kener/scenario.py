import sys,traceback
from pathlib import Path
from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    p=page
    try:
        password='W!6b'+sys.stdin.readline().strip()
        assert len(password)>32
        p.goto('/account/signin')
        if phase=='install': p.locator('#name').fill('Sol Chen')
        p.locator('#email').fill('sol@example.org')
        p.locator('#password').fill(password)
        p.locator('button[type=submit]').click()
        p.wait_for_url('**/manage/app/site-configurations')
        assert any(c['name']=='kener-user' and c['secure'] and c['httpOnly'] for c in p.context.cookies())
        name=p.locator('#siteName')
        if phase=='install':
            expect(name).to_have_value('Kener.ing')
            name.fill('Observatory')
            p.get_by_role('button',name='Save',exact=True).first.click()
            p.get_by_text('Site information saved successfully',exact=True).first.wait_for()
            p.reload()
        expect(name).to_have_value('Observatory')
        p.goto('/manage/app/monitors')
        toggle=p.locator('[aria-label="Toggle status page visibility for Status server"]')
        expect(toggle).to_be_visible()
        for state in (['hidden'] if phase=='install' else ['visible']):
            expect(toggle).to_have_attribute('aria-checked','true' if state=='hidden' else 'false')
            toggle.click()
            p.get_by_text('Status server is now '+state,exact=True).first.wait_for()
            p.reload()
            expect(toggle).to_have_attribute('aria-checked','false' if state=='hidden' else 'true')
        if phase=='restart':
            p.goto('/')
            expect(p.get_by_text('Status server',exact=True).first).to_be_visible()
            expect(p.locator('body')).to_contain_text('All Systems Operational')
    except Exception:
        print('Kener lines:',[x.lineno for x in traceback.extract_tb(sys.exc_info()[2])])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,pre')],animations='disabled')
        raise AssertionError('Kener lifecycle failed') from None
