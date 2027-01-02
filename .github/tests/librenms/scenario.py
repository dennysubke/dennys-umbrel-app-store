import subprocess
import sys
from playwright.sync_api import expect

def setup(page,secret):
    page.locator('input[name=username]').fill('operator',timeout=12000)
    page.locator('input[name=password]').fill(secret)
    page.locator('input[name=email]').fill('operator@example.test')
    page.locator('form button[type=submit]').first.click()
    page.get_by_text('operator',exact=True).first.wait_for(timeout=12000)
    print('Operator created')
    page.goto('/install/finish')
    if page.locator('#usage_reporting').is_checked():page.locator('label[for=usage_reporting]').click(position={'x':4,'y':5})
    assert not page.locator('#usage_reporting').is_checked()
    page.locator('.finalize-buttons:visible').first.click()
    page.locator('#modal-finished').wait_for(timeout=18000)
    print('Setup completed')

def login(page,secret):
    # The dashboard can redirect to a different landing page after setup.
    response=page.goto('/login',wait_until='domcontentloaded')
    assert response.status==200
    form=page.locator('form[name=logonform]')
    expect(form).to_be_visible()
    checks=form.evaluate("""f=>{const a=new URL(f.action);return [f.method==='post',a.protocol===location.protocol,a.hostname===location.hostname,a.port===location.port,a.pathname==='/login',a.href===location.origin+'/login']}""")
    print('Form method, scheme, host, port, path, exact:',checks)
    assert all(checks)
    form.locator('#username').fill('operator')
    form.locator('#password').fill(secret)
    with page.expect_response(lambda r:r.request.method=='POST' and r.url==response.url) as result:
        form.evaluate('f=>f.requestSubmit(f.querySelector("#login"))')
    print('Login HTTP',result.value.status)
    assert result.value.status in (302,303)
    page.wait_for_url(lambda url:url!=response.url,wait_until='domcontentloaded')
    # The dashboard can still navigate after DOMContentLoaded in Firefox.
    # Use a fresh tab in the same authenticated and network-restricted context.
    dashboard=page
    page=dashboard.context.new_page()
    page.set_default_timeout(45000)
    protected=page.goto('/devices',wait_until='domcontentloaded')
    dashboard.close()
    assert protected.status==200 and page.url==response.url.removesuffix('/login')+'/devices'
    expect(page.locator('#password')).to_have_count(0)
    cookies=[c for c in page.context.cookies(page.url) if c['name']=='denny_librenms_session']
    print('Session flags',[(c['secure'],c['httpOnly']) for c in cookies])
    assert cookies and all(c['secure'] and c['httpOnly'] for c in cookies)
    print('Login complete')
    return page

def verify(page,phase,fixture,version):
    assert version=='26.12.2'
    secret=sys.stdin.readline().strip()
    assert len(secret)>=36
    if phase=='install':
        page.goto('/')
        setup(page,secret)
    page=login(page,secret)
    if phase=='install':
        for step in ['device:add --v2c --community="$LIBRENMS_SNMP_COMMUNITY" --display-name="Atlas Studio" web','device:discover web','device:poll web']:
            print('Checking own fixture:',step.split()[0])
            job=subprocess.run(['docker','exec','librenms-host','docker','exec','-u','1000:1000','denny-librenms_web_1','sh','-ec','cd /opt/librenms && ./lnms '+step],capture_output=True,timeout=140)
            if job.returncode:
                raise RuntimeError('Local polling failed: '+step.split()[0])
    page.goto('/devices')
    expect(page.get_by_text('Atlas Studio',exact=False).first).to_be_visible(timeout=25000)
    page.goto('/ports')
    expect(page.get_by_text('eth0',exact=True).first).to_be_visible(timeout=25000)
    print('Local interface verified',phase)
