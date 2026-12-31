import time,re
def capture(p,mode,shot):
    p.get_by_role('button',name='Skip',exact=True).click(timeout=30000)
    p.get_by_role('button',name='Skip',exact=True).wait_for(state='hidden')
    stop=time.monotonic()+145
    while True:
        response=p.request.get('/api/v2/detections/recent')
        data=response.json() if response.ok else []
        if isinstance(data,list) and len(data)>=4 or time.monotonic()>stop:break
        time.sleep(4)
    print('api',response.status,len(data),list(data[0])[:16] if isinstance(data,list) and data else [])
    p.reload(wait_until='domcontentloaded')
    p.get_by_role('button',name='Dashboard',exact=True).first.wait_for()
    def snap(name):
        try:p.locator('[aria-busy=true]:visible, .animate-pulse:visible').first.wait_for(state='hidden',timeout=4000)
        except Exception:pass
        p.wait_for_timeout(1750)
        shot(name)
    snap('dashboard')
    print('detections',p.locator('a[href*="detections/"]').count())
    for key in ['Species','Summary','Activity Patterns','Live Audio']:
        try:
            p.get_by_role('button',name=key,exact=True).first.click(timeout=5500)
            snap(key.replace(' ',''))
        except Exception:print('not visible:',key)
