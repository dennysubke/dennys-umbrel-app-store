import time,secrets,sys
from pathlib import Path
server='http://127.0.0.1:18096'

def prepare(p):
    password=secrets.token_urlsafe(24)
    headers={'Authorization':'MediaBrowser Client="Fixture", Device="Test", DeviceId="studio34", Version="1.0"'}
    def call(path,body=None):
        r=p.request.fetch(server+path,method='GET' if body is None else 'POST',data=body,headers=headers)
        assert r.ok,(path.split('?')[0],r.status)
        return r
    call('/Startup/Configuration',dict(UICulture='en-US',MetadataCountryCode='US',PreferredMetadataLanguage='en'))
    call('/Startup/User')
    call('/Startup/User',dict(Name='studio',Password=password))
    call('/Startup/Complete',{})
    auth=call('/Users/AuthenticateByName',dict(Username='studio',Pw=password)).json()
    headers['Authorization']+=', Token="'+auth['AccessToken']+'"'
    call('/Library/VirtualFolders?name=Shorts&collectionType=movies&paths=/media&refreshLibrary=true',{})
    for _ in range(85):
        movies=call('/Items?Recursive=true&IncludeItemTypes=Movie').json()['Items']
        if len(movies)==8 and all(m.get('ImageTags',{}).get('Primary') for m in movies):break
        time.sleep(1)
    else:raise AssertionError(('movie scan',len(movies)))
    print('eight local films indexed')
    return password

def capture(p,mode,shot):
    password=prepare(p)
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
    print('signed in')
    p.get_by_role('textbox',name='Password',exact=True).wait_for(state='hidden')
    try:p.wait_for_load_state('networkidle',timeout=8000)
    except Exception:pass
    def view(name):
        print(name,p.get_by_role('button').count(),p.get_by_role('textbox').count())
        shot(name)
    view('home')
    for key in ['Shorts','Libraries','Search','Settings']:
        control=p.get_by_text(key,exact=True).or_(p.get_by_role('button',name=key,exact=True)).first
        if control.count() and control.is_visible():
            try:
                control.click(timeout=3500)
                p.wait_for_load_state('networkidle',timeout=4000)
                view(key.lower())
            except Exception:pass
