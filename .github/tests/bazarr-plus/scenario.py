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


def verify(page,phase,fixture,version):
    if phase=='install':
        first(page)
    else:
        page.wait_for_url(re.compile(r'/(discover|movies)([/?#].*)?$'))
    check(page,phase=='install')
    page.add_init_script("localStorage.setItem('bazarr-whats-new-seen','2.8.3')")
    page.goto('/movies')
    expect(page.get_by_text('Paper Lantern',exact=True).first).to_be_visible(timeout=45000)
    page.goto('/settings/subtitles')
    expect(page.get_by_text('Subtitle Folder',exact=True).first).to_be_visible(timeout=45000)
