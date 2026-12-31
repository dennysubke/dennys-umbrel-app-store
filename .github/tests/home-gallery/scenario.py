from pathlib import Path
from playwright.sync_api import expect


def indexed(p,count,timeout=240):
    import time
    deadline=time.monotonic()+timeout
    while True:
        response=p.request.get('/api/database.json?limit=100&probe='+str(time.monotonic_ns()),timeout=12000)
        status=response.status
        rows=response.json().get('data',[]) if status==200 else []
        response.dispose()
        if len(rows)>=count:return rows
        if time.monotonic()>=deadline:raise AssertionError((status,len(rows)))
        time.sleep(2)


def verify(p,phase,fixture,version):
    try:
        assert p.request.get('/api/version').json()['version']==version
        rows=indexed(p,2)
        assert len(rows)==2 and all(r['previews'] and r['similarityHash'] for r in rows)
        first=sorted(r['id'] for r in rows)[0]
        if phase=='install':
            tag=dict(type='userAction',targetIds=[first],actions=[dict(action='addTag',value='herbarium')])
            assert p.request.post('/api/events',data=tag,headers={'Origin':p.evaluate('location.origin')}).status==201
        saved=p.request.get('/api/events.json').json()['data']
        assert any(first in e['targetIds'] and {'action':'addTag','value':'herbarium'} in e['actions'] for e in saved)
        p.goto('/')
        p.wait_for_function("""()=>[...document.querySelectorAll('img.object-cover')].filter(i=>i.complete && i.naturalWidth>0).length>=2""")
        p.goto('/view/'+first)
        p.wait_for_function("""()=>[...document.images].some(i=>i.complete && i.naturalWidth>200)""")
        p.keyboard.press('i')
        expect(p.get_by_role('heading',name='Media Details')).to_be_visible()
        expect(p.locator('body')).to_contain_text('Study-')
        p.goto('/tags')
        expect(p.locator('body')).to_contain_text('herbarium')
    except Exception as exc:
        print(phase,type(exc).__name__,exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code')])
        raise AssertionError('Index check failed') from None
