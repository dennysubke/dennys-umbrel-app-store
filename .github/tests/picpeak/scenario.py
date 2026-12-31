import sys,secrets
from playwright.sync_api import expect

def capture(p,mode,shot):
    p.goto('/admin')
    field=p.locator('form input[type=text]:visible').first
    field.wait_for()
    shot('a')
    field.fill(sys.stdin.readline().strip())
    p.locator('form button[type=submit]:visible').first.click()
    p.locator('input[type=email]').fill('lina@example.org')
    key=secrets.token_urlsafe(22)+'Aa5!'
    for box in p.locator('input[type=password]').all(): box.fill(key)
    with p.expect_response('**/setup/admin') as admin:
        p.locator('form button[type=submit]:visible').first.click()
    assert admin.value.ok,admin.value.status
    p.locator('input[type=password]').first.wait_for(state='hidden')
    shot('b')
    resp=p.request.post(p.url.split('/setup')[0]+'/api/setup/complete',data={})
    print('completion',resp.status)
    for name,path in [('c','events'),('d','events/new'),('e','clients/calendar'),('f','branding')]:
        p.goto('/admin/'+path)
        p.wait_for_load_state('networkidle',timeout=12000)
        shot(name)
