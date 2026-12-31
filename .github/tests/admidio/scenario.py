import secrets
from urllib.parse import urlsplit
from playwright.sync_api import expect


def capture(p,mode,shot):
    p.set_default_timeout(16000)
    code='A3!'+secrets.token_hex(18)
    trace=[]
    p.on('response',lambda r:trace.append((urlsplit(r.url).path.split('/')[-1],r.status)) if r.request.resource_type in ('document','xhr','fetch') else None)
    try:
        p.goto('/install/installation.php')
        p.locator('#adm_organization_shortname').wait_for()
        shot('setup')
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
        shot('signin')
        p.locator('#usr_login_name').fill('robin')
        p.locator('#usr_password').fill(code)
        p.locator('#adm_button_login').click()
        p.wait_for_url(lambda u:'/modules/' in u)
        for path,name in [('groups-roles/groups_roles','groups'),('contacts/contacts','directory'),('events/events_new','events')]:
            p.goto('/modules/'+path+'.php')
            p.wait_for_load_state('networkidle')
            if p.locator('.cc-dismiss:visible').count():
                p.locator('.cc-dismiss:visible').first.click()
                p.locator('.cc-window:not(.cc-invisible)').first.wait_for(state='hidden')
            if name=='events':
                p.locator('#dat_headline').fill('Riverside ride and picnic')
                if p.locator('#dat_location:visible').count():
                    p.locator('#dat_location').fill('East Gate')
                p.locator('h1,h2').first.click()
            p.mouse.move(2,2)
            shot(name)
    except Exception as e:
        print('Capture',e.__traceback__.tb_lineno,type(e).__name__,trace[-8:])
        raise AssertionError('Check masked pane') from None
