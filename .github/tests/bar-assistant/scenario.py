import secrets
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect


def capture(p,mode,shot):
    p.set_default_timeout(30000)
    api=p.request
    endpoint='/bar/api/'
    try:
        def post(route,body,headers=None):
            response=api.post(endpoint+route,headers={'Accept':'application/json',**(headers or {})},data=body,timeout=240000)
            print(route,response.status)
            assert response.ok
            return response
        auth=dict(email='robin@example.org',password=secrets.token_urlsafe(27))
        post('auth/register',dict(name='Robin',**auth))
        key=post('auth/login',auth).json()['data']['token']
        headers={'Authorization':'Bearer '+key}
        loc=post('bars',dict(name='Juniper Room',options='cocktails',default_currency='EUR'),headers).headers['location']
        headers['Bar-Assistant-Bar-Id']=loc.rstrip('/').split('/')[-1]
        items=api.get(endpoint+'cocktails',headers=headers).json()['data']
        assert len(items)>2
        p.goto('/login')
        p.locator('#email').wait_for()
        shot('login')
        p.locator('#email').fill(auth['email'])
        p.locator('#password').fill(auth['password'])
        p.locator('.login-page__form button[type=submit]').click()
        p.wait_for_url(lambda u: urlsplit(u).path not in ('/login','/service-down'))
        for path,loc,name in [('/cocktails','.cocktail-grid-item','recipes'),('/ingredients','.ingredient-grid-item__title','shelf'),('/cocktails/'+items[0]['slug'],'h1, h2','detail')]:
            p.goto(path)
            if name=='detail':
                expect(p.locator('body')).to_contain_text(items[0]['name'])
            else:
                p.locator(loc).nth(2).wait_for()
            p.wait_for_load_state('networkidle')
            p.evaluate('Promise.all(Array.from(document.images).filter(i=>i.getBoundingClientRect().top<innerHeight).map(i=>i.decode().catch(()=>null)))')
            shot(name)
    except Exception as e:
        print('Capture',e.__traceback__.tb_lineno,type(e).__name__)
        raise AssertionError('Check masked pane') from None
