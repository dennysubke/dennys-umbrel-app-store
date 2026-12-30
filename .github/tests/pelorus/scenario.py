from pathlib import Path
from urllib.parse import urlsplit
import time
API='/selkies/api/pelorus/'
def action(p,name,**args):
    res=p.request.post(API+'tool',data=dict(name=name,arguments=args))
    assert res.ok, (name,res.status)
    d=res.json()
    assert d['failed'] is False,name


def verify(page,phase,fixture,version):
    p=page
    p.set_viewport_size({'width':1440,'height':704})
    stage='split'
    try:
        p.goto('/',wait_until='domcontentloaded')
        p.frame_locator('iframe.pane-left').get_by_text('Add a model',exact=True).first.wait_for()
        p.frame_locator('iframe.pane-right').locator('canvas').first.wait_for(state='attached')
        stage='desktop'
        def view():
            res=p.request.get(API+'desktop')
            return res.json() if res.ok else {}
        def until(predicate):
            end=time.monotonic()+60
            while time.monotonic()<end:
                if predicate(view()):return
                p.wait_for_timeout(450)
            raise AssertionError(stage)
        until(lambda d:d.get('outputs'))
        stage='launch'
        action(p,'launch',app='Calculator')
        until(lambda d:any(w['app_id']=='org.gnome.Calculator' and w['mapped'] for w in d.get('windows',[])))
        stage='input'
        action(p,'type',text='124*36',enter=True)
        stage='inspect'
        res=p.request.post(API+'tool',data={'name':'look','arguments':{}}).json()
        assert not res['failed'] and 'calculator' in res['text'].lower()
    except Exception:
        print(phase,stage)
        if urlsplit(p.url).path=='/' and p.locator('iframe.pane-right').count():
            Path('diagnostics').mkdir(exist_ok=True)
            p.screenshot(path='diagnostics/panes.png',mask=[p.locator('iframe.pane-left')])
        raise
