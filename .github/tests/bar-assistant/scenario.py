import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(p,phase,fixture,version):
    api=p.request
    endpoint='/bar/api/'
    password=sys.stdin.readline().strip()
    assert len(password)>24
    try:
        info=api.get(endpoint+'server/version',timeout=90000).json()['data']
        assert info['version'].lstrip('v')==version and info['search_version']=='1.60.2'
        assert '5.15.1' in api.get('/config.js').text()
        assert api.get('/search/indexes').status in (401,403)
        public={'Accept':'application/json'}
        assert api.get(endpoint+'bars',headers=public).status==401
        def post(route,body,headers=None):
            response=api.post(endpoint+route,headers={'Accept':'application/json',**(headers or {})},data=body,timeout=240000)
            print(route,response.status)
            assert response.ok
            return response
        auth=dict(email='robin@example.org',password=password)
        if phase=='install':
            post('auth/register',dict(name='Robin',**auth))
        key=post('auth/login',auth).json()['data']['token']
        headers={'Authorization':'Bearer '+key,**public}
        if phase=='install':
            post('bars',dict(name='Juniper Room',options='cocktails',default_currency='EUR'),headers)
        bars=api.get(endpoint+'bars',headers=headers).json()['data']
        assert len(bars)==1 and bars[0]['name']=='Juniper Room'
        headers['Bar-Assistant-Bar-Id']=str(bars[0]['id'])
        label='Garden pear cordial'
        stamp=fixture/'ingredient-id'
        if phase=='install':
            response=post('ingredients',dict(name=label),headers)
            ident=response.headers['location'].rstrip('/').split('/')[-1]
            assert ident.isdecimal()
            stamp.write_text(ident)
        item=api.get(endpoint+'ingredients/'+stamp.read_text(),headers=headers).json()['data']
        assert item['name']==label
        items=api.get(endpoint+'cocktails',headers=headers).json()['data']
        assert len(items)>2
        p.goto('/login')
        p.locator('#email').fill(auth['email'])
        p.locator('#password').fill(password)
        p.locator('.login-page__form button[type=submit]').click()
        p.wait_for_url(lambda u: urlsplit(u).path not in ('/login','/service-down'))
        p.goto('/cocktails')
        p.locator('.cocktail-grid-item').nth(2).wait_for()
        p.goto('/cocktails/'+items[0]['slug'])
        expect(p.locator('body')).to_contain_text(items[0]['name'])
        expect(p.locator('body')).to_contain_text('Ingredients')
    except Exception as exc:
        print(phase,type(exc).__name__,exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code')])
        raise AssertionError('Recipe check failed') from None
