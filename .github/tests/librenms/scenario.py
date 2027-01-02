from urllib.parse import urlsplit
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
    for path in ['/', '/login','/','/login']:
        resp=page.goto(path)
        u=urlsplit(page.url).path
        print('Navigation',resp.status,u if u in ['/','/login','/install','/install/finish','/install/user','/app-auth','/auth/login','/index.php'] else 'other', 'fields',page.locator('input[name=username]').count(), 'wizard',page.locator('#modal-finished').count())
        if page.locator('#username:visible').count():break
        page.wait_for_load_state('networkidle')
    page.locator('#username').fill('operator',timeout=15000)
    page.locator('#password').fill(secret)
    page.locator('#login').first.click()
    page.wait_for_load_state('networkidle')
    assert not page.locator('#password:visible').count()
    print('Login complete')

def verify(page,phase,fixture,version):
    assert version=='26.12.2'
    secret=sys.stdin.readline().strip()
    assert len(secret)>=36
    if phase=='install':
        page.goto('/')
        setup(page,secret)
    page.on('response',lambda r:print('Main response',r.status) if r.request.is_navigation_request() else None)
    login(page,secret)
    if phase=='install':
        for step in ['device:add --v2c --community="$LIBRENMS_SNMP_COMMUNITY" --display-name="Atlas Studio" localhost','device:discover localhost','device:poll localhost']:
            print('Checking own fixture:',step.split()[0])
            job=subprocess.run(['docker','exec','librenms-host','docker','exec','-u','1000:1000','denny-librenms_web_1','sh','-ec','cd /opt/librenms && ./lnms '+step],capture_output=True,timeout=140)
            if job.returncode:
                raise RuntimeError('Local polling failed: '+step.split()[0])
    page.goto('/devices')
    expect(page.get_by_text('Atlas Studio',exact=False).first).to_be_visible(timeout=25000)
    page.goto('/ports')
    expect(page.get_by_text('eth0',exact=True).first).to_be_visible(timeout=25000)
    print('Local interface verified',phase)
