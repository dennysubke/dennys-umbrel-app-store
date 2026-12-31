import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(p,phase,fixture,version):
    secret=sys.stdin.readline().strip()
    assert len(secret)>32
    code='A3!'+secret
    try:
        assert p.request.get('/adm_my_files/config.php',max_redirects=0).status==403
        if phase=='install':
            p.goto('/install/installation.php')
            p.locator('#adm_organization_shortname').wait_for()
            expect(p.locator('body')).to_contain_text('Installation version '+version)
            for k,v in [('shortname','SPIN'),('longname','Spin Cycle Club'),('email','club@example.org')]:
                p.locator('#adm_organization_'+k).fill(v)
            p.locator('#adm_next_page').click()
            for k,v in [('last_name','Green'),('first_name','Robin'),('email','robin@example.org'),('login','robin'),('password',code),('password_confirm',code)]:
                p.locator('#adm_user_'+k).fill(v)
            with p.expect_response(lambda r:'step=start_installation' in r.url,timeout=60000) as result:
                p.locator('#adm_next_page').click()
            assert result.value.json()['status']=='success'
        p.goto('/system/login.php')
        p.locator('#usr_login_name').wait_for()
        p.locator('#usr_login_name').fill('robin')
        p.locator('#usr_password').fill(code)
        p.locator('#adm_button_login').click()
        p.wait_for_url(lambda u:'/modules/' in u)
        p.goto('/modules/contacts/contacts.php')
        expect(p.locator('body')).to_contain_text('Spin Cycle Club')
        expect(p.locator('tbody tr').filter(has_text='Green').first).to_contain_text('Robin')
        p.goto('/modules/groups-roles/groups_roles.php')
        expect(p.locator('body')).to_contain_text('Administrator')
        expect(p.locator('body')).to_contain_text('Show permissions')
        p.goto('/modules/events/events_new.php')
        p.locator('#dat_headline').fill('Riverside ride and picnic')
        p.locator('#dat_location').fill('East Gate')
        expect(p.locator('#adm_button_save')).to_be_enabled()
    except Exception as exc:
        print(phase,type(exc).__name__,exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code')])
        raise AssertionError('Membership check failed') from None
