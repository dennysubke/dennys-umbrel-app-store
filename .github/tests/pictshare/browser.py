import sys
from playwright.sync_api import sync_playwright,expect
from scenario import capture
url='http://umbrel.local'
with sync_playwright() as pw:
    browser=pw.chromium.launch(args=['--host-resolver-rules=MAP umbrel.local '+sys.argv[1].split('//')[1]])
    p=browser.new_page(base_url=url,viewport={'width':1360,'height':820},device_scale_factor=1.5,locale='en-US')
    p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else r.abort())
    def shot(name):
        p.evaluate('document.fonts.ready')
        p.screenshot(path='shots/'+name+'.png',animations='disabled',mask=[p.locator('input[type=password]')])
    p.goto(url)
    try: capture(p,sys.argv[2],shot)
    except Exception:
        print('visible buttons:',p.locator('button:visible').count())
        print('cards',p.locator('.uploads-select').count(),'images',p.locator('img').count())
        import traceback
        print([(f.name,f.lineno) for f in traceback.extract_tb(sys.exc_info()[2]) if f.filename.endswith('scenario.py')])
        sys.exit(1)
    browser.close()
