from pathlib import Path
from urllib.parse import urlsplit


def verify(page,phase,fixture,version):
    origin=urlsplit(page.url).netloc
    page.route('**/*',lambda r:r.continue_() if urlsplit(r.request.url).netloc==origin else r.abort())
    stage='index'
    try:
        page.set_viewport_size({'width':1440,'height':704})
        page.goto('/')
        page.locator('a[href*="target=Local"]').first.wait_for(state='visible')
        def view(name,target,title,graphs):
            nonlocal stage
            stage=name
            response=page.goto('/smokeping/smokeping.cgi?target='+target)
            assert response.ok
            page.wait_for_function('(s)=>document.body.innerText.toLowerCase().includes(s.toLowerCase())',arg=title)
            page.wait_for_function('n=>Array.from(document.images).filter(i=>i.complete && i.naturalWidth>300).length>=n',arg=graphs)
            if phase=='install':
                Path('shots').mkdir(exist_ok=True)
                page.screenshot(path='shots/'+name+'.png')
        view('services','Local','Local services',3)
        view('gateway','Local.Gateway','Web gateway',1)
        view('charts','_charts','Top Standard Deviation',0)
        if phase=='install':
            view('median','_charts.median','Top Median Roundtrip Time',0)
            import time
            view('zoom','Local.Graphs&displaymode=n&start='+str(int(time.time())-178)+'&end=now','Graph controls',1)
    except Exception:
        print(phase,stage,page.locator('img').count())
        if urlsplit(page.url).netloc==origin and not page.locator('input[type=password]').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input')])
        raise

if __name__=='__main__':
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        p=browser.new_page(base_url='http://127.0.0.1:39101')
        p.goto('/')
        verify(p,'install',None,'2.9.0')
        browser.close()
