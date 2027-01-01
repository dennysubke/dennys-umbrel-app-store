import re,time
from playwright.sync_api import expect

def first(page):
    page.get_by_role('button',name=re.compile('set up later',re.I)).click()
    page.get_by_role('button',name=re.compile('^leave setup$',re.I)).click()
    page.wait_for_url('**/discover*')

def check(page,create):
    def call(method,path,data=None):
        res=page.evaluate("""async ([method,path,data])=>{const r=await fetch('/api/'+path,{method,headers:{'X-API-KEY':window.Bazarr.apiKey,'Content-Type':'application/json'},body:data?JSON.stringify(data):undefined});return [r.status,r.ok?await r.json().catch(()=>null):null]}""",[method,path,data])
        if not 200<=res[0]<300:raise AssertionError((method,path,res[0]))
        return res[1]
    path='system/media-sources'
    if create:
        folder=call('POST',path,{'name':'Studio cuts','library':{'path':'/media','content_kind':'movie'},'scan_frequency_hours':0})
        call('POST',path+'/'+str(folder['id'])+'/scan')
    assert any(s['name']=='Studio cuts' for s in call('GET',path))
    until=time.monotonic()+80
    while time.monotonic()<until:
        data=call('GET','sources/items')
        if data['total']>=3 and 'Lantern' in str(data['data']):return
        time.sleep(1)
    raise AssertionError('Local scan incomplete')
from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    page.add_init_script("localStorage.setItem('bazarr-whats-new-seen','2.8.3')")
    page.goto('/')
    first(page)
    check(page,True)
    for name,url,txt in [('movies','movies','Lantern'),('languages','settings/languages','Languages Filter'),('subtitles','settings/subtitles','Subtitle Folder'),('connect','settings/connections','Sonarr')]:
        page.goto('/'+url)
        try: page.get_by_text(re.compile(txt,re.I)).first.wait_for(timeout=9000)
        except Exception: print('Check label',name)
        page.evaluate('document.fonts.ready')
        if page.locator('input[type=password]:visible, [role=dialog]:visible').count():continue
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    browser.close()
