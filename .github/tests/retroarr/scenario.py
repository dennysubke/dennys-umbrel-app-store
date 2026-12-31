import sys,re
from pathlib import Path

def verify(p,phase,fixture,version):
    try:
        key=sys.stdin.readline().strip()
        assert re.fullmatch('[a-zA-Z0-9_-]{43}',key)
        api=p.request
        auth={'X-Api-Key':key}
        route='/api/v3/collection'
        assert api.get(route).status==401
        field=p.locator('.modal input[type=text]:visible')
        field.fill(key,timeout=30000)
        field.press('Enter')
        field.wait_for(state='hidden')
        name='Late Night Picks'
        title='Lantern Valley'
        if phase=='install':
            game=api.post('/api/v3/game',headers=auth,data={'title':title,'platformId':50,'year':1994})
            assert game.status==201
            group=api.post(route,headers=auth,data={'name':name})
            assert group.status==201
            assert api.post(f"{route}/{group.json()['id']}/games",headers=auth,data={'gameId':game.json()['id']}).ok
        group=next(c for c in api.get(route,headers=auth).json() if c['name']==name)
        assert group['gameCount']==1
        data=api.get(f"{route}/{group['id']}",headers=auth).json()
        assert [x['title'] for x in data['games']]==[title]
        p.goto('/collections')
        p.locator('h3').filter(has_text=name).first.click(timeout=30000)
        p.locator('.collection-row-title').filter(has_text=title).first.wait_for(timeout=20000)
        print(phase,'verified API protection, collection and membership')
    except Exception as exc:
        print(phase,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code,.modal,[role=alert]')])
        raise AssertionError('RetroArr browser check failed') from None
