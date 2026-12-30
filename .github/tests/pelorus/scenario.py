import time
API='/selkies/api/pelorus/'
def action(p,name,**args):
    res=p.request.post(API+'tool',data=dict(name=name,arguments=args))
    assert res.ok, (name,res.status)
    d=res.json()
    print(name,d.get('failed'),str(d.get('text',''))[:85])
    return d
def capture(p):
    p.goto('/',wait_until='domcontentloaded')
    p.frame_locator('iframe.pane-left').get_by_text('Add a model',exact=True).first.wait_for(timeout=20000)
    p.frame_locator('iframe.pane-right').locator('canvas').first.wait_for(state='attached')
    def shot(name):
        p.mouse.move(8,8)
        p.wait_for_timeout(1700)
        assert not any(f.locator('input[type=password]').evaluate_all('els=>els.some(e=>!!e.value)') for f in p.frames)
        p.screenshot(path='shots/'+name+'.png')
    shot('split')
    action(p,'launch',app='Calculator')
    action(p,'type',text='124*36',enter=True)
    shot('math')
    p.goto('/selkies/',wait_until='domcontentloaded');p.locator('canvas').first.wait_for(state='attached');p.wait_for_timeout(2400)
    shot('calc')
    action(p,'launch',app='Text Editor')
    action(p,'type',text='FIELD NOTES    /    NORTH PIER\n\nSite visit   •   09:30\n\n1. Check the tide chart\n2. Photograph the east breakwater\n3. Mark the return route')
    shot('notes')
    action(p,'launch',app='Files');shot('files')
    print('windows',str(p.request.get(API+'desktop').json()['windows'])[:325])
