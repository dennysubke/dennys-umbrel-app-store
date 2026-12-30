def add(p,name,num):
    res=p.request.get('/add2futurewatchlist',params=dict(ComicName=name,Issue='1',Publisher='Orbit Press',ShipDate='2028-01-'+str(12+num*7),weeknumber=str(2+num),year='2028'))
    assert res.ok
def capture(p):
    import os
    p.route('**/*',lambda route:route.continue_() if route.request.url.startswith(os.environ['BASE']+'/') else route.abort())
    for j,title in enumerate(['Signal Harbor','Jade Observatory','Night Ferry']):add(p,title,j)
    for j,url in enumerate(['/upcoming#tabs-2','/manage','/storyarc_main','/manage#tabs-2','/manage#tabs-3']):
        res=p.goto(url,wait_until='domcontentloaded')
        print(j,res.status)
        if not res.ok:continue
        p.locator('body').wait_for()
        p.evaluate('document.fonts.ready')
        p.wait_for_timeout(1250)
        if p.locator('input[type=password]:visible').count():continue
        p.screenshot(path=f'shots/view{j}.png',mask=[p.locator('input[value]:not([type=submit]):not([type=button]):visible')])
