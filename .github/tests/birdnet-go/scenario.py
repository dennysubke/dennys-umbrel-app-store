import time,re
def capture(p,mode,shot):
    p.get_by_role('button',name='Skip',exact=True).click(timeout=30000)
    p.get_by_role('button',name='Skip',exact=True).wait_for(state='hidden')
    stop=time.monotonic()+140
    while True:
        response=p.request.get('/api/v2/detections/recent')
        data=response.json() if response.ok else []
        if isinstance(data,list) and len(data)>=2 or time.monotonic()>stop:break
        time.sleep(4)
    print('api',response.status,len(data),list(data[0])[:16] if isinstance(data,list) and data else [])
    p.reload(wait_until='domcontentloaded')
    p.get_by_role('button',name='Dashboard',exact=True).first.wait_for()
    def snap(name):
        try:p.locator('[aria-busy=true]:visible, .animate-pulse:visible').first.wait_for(state='hidden',timeout=4000)
        except Exception:pass
        p.wait_for_timeout(1750)
        shot(name)
    p.get_by_text('Recent Detections',exact=True).first.wait_for()
    snap('woodland')
    p.get_by_text('Recent Detections',exact=True).first.evaluate("e=>e.scrollIntoView({block:'start'})")
    snap('cards')
    p.get_by_role('button',name='Summary',exact=True).first.click()
    snap('trends')
    for i,rec in enumerate(data[:2]):
        p.goto('/ui/detections/'+str(int(rec['id'])),wait_until='domcontentloaded')
        try:p.get_by_text(rec['commonName'],exact=False).first.wait_for(timeout=10000)
        except Exception:pass
        snap('call'+str(i))
