import os,secrets
from playwright.sync_api import expect

def capture(p,mode,shot):
    p.set_default_timeout(12000)
    password='Az9!'+secrets.token_hex(10)
    email='robin@example.org'
    def post(path,data,headers=None):
        r=p.request.post('/api/v1/'+path,data=data,headers=headers or {})
        print(path,r.status)
        assert r.ok and r.json()['success']
        return r.json()['data']
    user=dict(firstName='Robin',lastName='Green',email=email,password=password)
    a=post('auth/register',dict(user=user,setupToken=os.environ.pop('SETUP_TOKEN')))
    headers={'Authorization':'Bearer '+a['token']}
    ids=[]
    for name,path in [('Dashboard','/dashboard'),('Sign in','/login'),('Health API','/api/v1/health'),('Registration','/register')]:
        item=post('monitors',dict(type='http',url='http://127.0.0.1:52345'+path,name=name,interval=60000,isActive=True),headers)
        ids.append(item.get('_id') or item.get('id'))
    p.goto('/login')
    p.locator('input[name=email]').fill(email)
    p.locator('input[name=password]').fill(password)
    p.locator('button[type=submit]').click()
    p.wait_for_url('**/dashboard')
    skip=p.get_by_role('button',name='Skip',exact=True)
    star=p.get_by_text('Star Checkmate',exact=True)
    skip.click()
    skip.wait_for(state='hidden')
    star.locator('..').get_by_role('button').click()
    star.wait_for(state='hidden')
    for label,path in [('overview','/dashboard'),('monitors','/uptime'),('detail','/uptime/'+str(ids[2])+'/'),('create','/uptime/create')]:
        if label!='overview': p.goto(path)
        try:
            if label in ['overview','monitors','detail']: p.get_by_text('Health API',exact=False).first.wait_for()
            else: p.locator('input:visible').first.wait_for()
        except Exception: print(label,'inspect visual state')
        p.evaluate('document.fonts.ready')
        if skip.is_visible(): skip.click()
        if star.is_visible(): star.locator('..').get_by_role('button').click()
        star.wait_for(state='hidden')
        p.mouse.move(1,1)
        shot(label)
