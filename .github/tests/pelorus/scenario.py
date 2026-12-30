import time

def capture(p):
    p.goto('/',wait_until='domcontentloaded')
    p.locator('iframe.pane-right').wait_for()
    end=time.monotonic()+45
    while time.monotonic()<end:
        if any(f.locator('canvas').count() for f in p.frames):break
        p.wait_for_timeout(400)
    p.wait_for_timeout(2600)
    def shot(name):
        p.screenshot(path='shots/'+name+'.png',mask=[f.locator('input[type=password]') for f in p.frames])
    shot('split')
    for f in p.frames:
        print('controls',f.locator('button').evaluate_all('els=>els.map(e=>e.title||e.innerText||e.ariaLabel).slice(0,20)'))
    for name in ['desktop','tools']:
        res=p.request.get('/selkies/api/pelorus/'+name)
        print('route',name,res.status)
        if 'json' in res.headers.get('content-type',''):
            data=res.json();print('structure',list(data)[:9] if isinstance(data,dict) else len(data))
    p.goto('/selkies/',wait_until='domcontentloaded');p.locator('canvas').first.wait_for(state='attached');p.wait_for_timeout(3600)
    shot('desk')
    p.mouse.click(23,681);p.wait_for_timeout(950);shot('menu')
    p.goto('/selkies/pelorus/',wait_until='domcontentloaded');p.wait_for_timeout(1500);shot('agent')
