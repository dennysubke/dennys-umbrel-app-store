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
    def post(path,data):
        return p.evaluate("""async ([path,data])=>(await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})).status""",[path,data])
    assert post('setup/complete',{}) in (200,201,204)
    def create(name,day,client):
        status=post('admin/events',dict(event_name=name,event_type='other',event_date=day,customer_name=client,customer_email='contact@example.org',admin_email='lina@example.org',require_password=True,password=secrets.token_urlsafe(24)+'9a!',expiration_days=90))
        assert status in (200,201),status
    create('Alpine Light','2026-12-29','Larch Studio')
    create('Paper Lanterns','2026-12-24','June Park')
    create('Saltwater Sessions','2026-12-19','Tide Club')
    create('The Winter Market','2026-12-08','Linden Square')
    for name,path in [('g','events'),('h','events/new'),('i','branding'),('j','dashboard')]:
        p.goto('/admin/'+path)
        p.wait_for_load_state('networkidle',timeout=12000)
        later=p.get_by_role('button',name='Maybe later',exact=True)
        if later.is_visible():
            later.click()
            later.wait_for(state='hidden')
        if name=='g': expect(p.get_by_text('Alpine Light',exact=True).first).to_be_visible()
        p.wait_for_load_state('networkidle',timeout=12000)
        shot(name)
