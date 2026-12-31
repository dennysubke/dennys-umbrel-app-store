import time,secrets,sys
from pathlib import Path
server='http://127.0.0.1:18096'

def prepare(p,password):
    headers={'Authorization':'MediaBrowser Client="Fixture", Device="Test", DeviceId="studio34", Version="1.0"'}
    def call(path,body=None):
        r=p.request.fetch(server+path,method='GET' if body is None else 'POST',data=body,headers=headers)
        if not r.ok:print(path.split("?")[0],r.status)
        assert r.ok,(path.split('?')[0],r.status)
        return r
    call('/Startup/Configuration',dict(UICulture='en-US',MetadataCountryCode='US',PreferredMetadataLanguage='en'))
    call('/Startup/User')
    call('/Startup/User',dict(Name='studio',Password=password))
    call('/Startup/Complete',{})
    auth=call('/Users/AuthenticateByName',dict(Username='studio',Pw=password)).json()
    headers['Authorization']+=', Token="'+auth['AccessToken']+'"'
    call('/Library/VirtualFolders?name=Shorts&collectionType=movies&paths=/media&refreshLibrary=false',{'LibraryOptions':{'TypeOptions':[dict(Type='Movie',MetadataFetchers=[],ImageFetchers=[])], 'EnableRealtimeMonitor':False}})
    call('/Library/Refresh',{})
    for attempt in range(135):
        movies=call('/Items?Recursive=true&IncludeItemTypes=Movie').json()['Items']
        if attempt in (0,15,45,90,134):print("index",attempt,len(movies),sum(bool(m.get("ImageTags",{}).get("Primary")) for m in movies))
        if attempt==45 and not movies:call("/Library/Refresh",{})
        if len(movies)==8 and all(m.get('ImageTags',{}).get('Primary') for m in movies):break
        time.sleep(1)
    else:raise AssertionError(('movie scan',len(movies)))
    print('eight local films indexed')


def posters(p,images,min_pixels,timeout=22):
    from io import BytesIO
    from PIL import Image
    end=time.monotonic()+timeout
    while True:
        image=Image.open(BytesIO(p.screenshot())).convert('RGB').resize((136,82))
        n=sum(max(c)-min(c)>45 for c in image.crop((10,12,135,80)).get_flattened_data())
        if n>min_pixels and len(images)>=3:return True
        if time.monotonic()>end:return False
        p.wait_for_timeout(350)

def verify(p,phase,fixture,version):
    password=sys.stdin.readline().strip()
    assert password and p.request.get('/version.json').json()['version']==version
    if phase=='install':prepare(p,password)
    images=set()
    def seen(r):
        if r.ok and r.url.startswith(server+'/') and '/images/primary' in r.url.lower():
            images.add(r.url.split('?')[0])
    p.on('response',seen)
    logged=False
    try:
        p.locator('flt-semantics-placeholder').evaluate('(e)=>e.click()')
        box=p.get_by_role('textbox',name='Server',exact=True)
        box.click(timeout=12000)
        p.keyboard.insert_text(server)
        p.keyboard.press('Enter')
        for name,value in [('Username','studio'),('Password',password)]:
            field=p.get_by_role('textbox',name=name,exact=True)
            field.click(timeout=15000)
            field.evaluate('(e)=>e.focus()')
            p.wait_for_function("n=>document.activeElement?.shadowRoot?.activeElement?.getAttribute('aria-label')===n || document.activeElement?.getAttribute('aria-label')===n",arg=name,timeout=3500)
            p.keyboard.insert_text(value)
            field.evaluate('(e,n)=>{if(e.value.length!==n)throw Error("incomplete field")}',len(value))
        with p.expect_response(lambda r:'/users/authenticatebyname' in r.url.lower(),timeout=20000) as response:
            p.get_by_role('button',name='Log in',exact=True).click()
        r=response.value
        print('authentication status',r.status,'complete input',r.request.post_data_json.get('Pw')==password)
        assert r.ok and r.request.post_data_json.get('Pw')==password
        p.get_by_role('textbox',name='Password',exact=True).wait_for(state='hidden')
        logged=True
        p.get_by_text('Shorts',exact=False).first.wait_for(timeout=30000)
        assert posters(p,images,260,35)
        assert len(images)>=3
        print(phase,'signed in and rendered Jellyfin shelf with',len(images),'posters')
    except Exception as exc:
        print(phase,type(exc).__name__,'line',exc.__traceback__.tb_lineno,'poster responses',len(images))
        Path('diagnostics').mkdir(exist_ok=True)
        if logged:p.screenshot(path='diagnostics/panes.png')
        else:p.screenshot(path='diagnostics/panes.png',clip={'x':0,'y':0,'width':1000,'height':130})
        raise AssertionError('Fladder check failed') from None
