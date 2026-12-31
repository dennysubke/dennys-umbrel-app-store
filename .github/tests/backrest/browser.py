import json,sys,urllib.request
from playwright.sync_api import sync_playwright
from scenario import seed
url=sys.argv[1]
def call(method,data):
    req=urllib.request.Request(url+'/v1.Backrest/'+method,json.dumps(data).encode(),{'Content-Type':'application/json','Connect-Protocol-Version':'1'})
    with urllib.request.urlopen(req,timeout=90) as r:
        return json.load(r)
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    p=browser.new_page(viewport={'width':1360,'height':820},device_scale_factor=1.5,locale='en-US')
    p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else r.abort())
    def shot(name):
        p.evaluate('document.fonts.ready')
        p.screenshot(path='shots/'+name+'.png',animations='disabled',mask=[p.locator('input[type=password]')])
    p.goto(url)
    p.get_by_role('dialog').wait_for(timeout=20000)
    shot('fresh')
    p.goto('about:blank')
    seed(call)
    p.goto(url+'/#/plan/Studio')
    p.get_by_role('tab',name='List View').click()
    row=p.locator('[data-op-type="Snapshot"][data-status="success"]').first
    row.wait_for(timeout=60000)
    shot('history')
    p.goto(url+'/')
    p.get_by_test_id('sidebar-item-plan-Studio').wait_for()
    p.evaluate('new Promise(done=>setTimeout(done,1500))')
    shot('overview')
    p.goto(url+'/#/repo/Vault')
    p.get_by_role('tab',name='List View').click()
    row.wait_for()
    shot('repository')
    row.get_by_text('Snapshot Browser').click()
    p.get_by_test_id('snapshot-browser-entry').first.wait_for()
    shot('browse')
    browser.close()
