import json,re,secrets
from playwright.sync_api import expect

def account(page,origin,pwd,create):
    api=page.context.request
    def post(path,body):
        res=api.post(origin+'/api/'+path,data=body,headers={'Origin':origin,'Accept':'application/json'},max_redirects=0)
        if not res.ok: raise AssertionError((path,res.status))
        return res.json()
    auth=dict(email='robin@example.com',password=pwd)
    if create:
        post('auth/setup',dict(auth,instanceName='Parcel Studio',displayName='Robin'))
        post('user/preferences',dict(theme='dark',timeZone='UTC',showUpdateNotifications=False,defaultView='list',startPage='files'))
    else:post('auth/sign-in',auth)
    page.goto(origin+'/files')
    page.get_by_role('button',name='New',exact=True).wait_for()
    return post

def send(page,origin,name,body):
    res=page.context.request.post(origin+'/api/files/files',headers={'Origin':origin,'Accept':'application/json'},multipart={'files':{'name':name,'mimeType':'text/plain','buffer':body},'manifest':json.dumps([{'clientKey':name,'originalName':name}])})
    if res.status!=201: raise AssertionError(('Upload',res.status))
    return res.json()['uploadedFiles'][0]['id']
from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    post=account(page,origin,secrets.token_urlsafe(27),True)
    for folder in ['Book covers','Field recordings','Ink proofs','Winter archive']:
        old=post('files/folders',dict(name=folder))['folder']['id']
    for title in ['Printing schedule','Reprint request','Workshop notes']:
        send(page,origin,title+'.txt',('Parcel Studio: '+title).encode())
    post('files/folders/'+old+'/trash',{})
    for path,text in [('files','Printing schedule'),('trash','Winter archive'),('clean-up','Duplicates'),('recent','Workshop notes')]:
        page.goto('/'+path)
        try: page.get_by_text(re.compile(text,re.I)).first.wait_for(timeout=9000)
        except Exception:print('Check layout:',path)
        page.evaluate('document.fonts.ready')
        if not page.locator('[role=dialog]:visible,input[type=password]:visible').count():page.screenshot(path='screens/'+path+'.png',animations='disabled')
    browser.close()
