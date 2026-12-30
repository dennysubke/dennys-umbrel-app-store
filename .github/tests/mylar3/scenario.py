def add(p,name,num):
    res=p.request.get('/add2futurewatchlist',params=dict(ComicName=name,Issue='1',Publisher='Orbit Press',ShipDate='2028-01-'+str(12+num*7),weeknumber=str(2+num),year='2028'))
    assert res.ok
def capture(p):
    import os
    p.route('**/*',lambda route:route.continue_() if route.request.url.startswith(os.environ['BASE']+'/') else route.abort())
    for j,title in enumerate(['Signal Harbor','Jade Observatory','Night Ferry']):add(p,title,j)
    for j,url in enumerate(['/upcoming','/manage','/storyarc_main']):
        res=p.goto(url,wait_until='domcontentloaded')
        assert res and res.ok
        p.locator('body').wait_for()
        p.evaluate('document.fonts.ready')
        if j==0:
            p.locator('a[href="#tabs-2"]').first.click()
            p.get_by_text('Signal Harbor',exact=True).first.wait_for(timeout=4000)
            p.evaluate('window.scrollTo(0,document.documentElement.scrollHeight)')
        p.wait_for_timeout(900)
        assert not p.locator('input[type=password]:visible').count()
        p.mouse.move(8,8)
        if not p.evaluate("()=>[...document.querySelectorAll('input:not([type=hidden])')].some(e=>/[A-Za-z0-9_-]{26,}/.test(e.value))"):p.screenshot(path=f'shots/view{j}.png')
