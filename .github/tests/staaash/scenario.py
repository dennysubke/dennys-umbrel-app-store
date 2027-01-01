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

import sys

def verify(page,phase,fixture,version):
    pwd=sys.stdin.readline().strip()
    assert len(pwd)>=36
    origin=page.evaluate('location.origin')
    account(page,origin,pwd,phase=='install')
    saved=fixture/'item-id'
    data=b'Ink, paper and a spare roller.'
    if phase=='install':
        saved.write_text(str(send(page,origin,'Studio supplies.txt',data)))
    uid=saved.read_text()
    assert re.fullmatch('[a-zA-Z0-9_-]+',uid)
    page.reload()
    expect(page.get_by_role('row').filter(has_text='Studio supplies.txt')).to_be_visible()
    response=page.context.request.get(origin+'/api/files/files/'+uid+'/download',max_redirects=0)
    assert response.ok and response.body()==data
