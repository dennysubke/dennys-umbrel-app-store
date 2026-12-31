import os,re,time,json
from pathlib import Path
from playwright.sync_api import expect

def run(p,phase,fixture):
    install=phase=='install'
    p.goto('/signup' if install else '/login',wait_until='domcontentloaded')
    if install:
        p.locator('input[autocomplete=name]').fill('Paper Studio')
    email=p.locator('input[autocomplete=email]')
    email.fill('studio@example.com')
    try:
        p.locator('input[type=password]').first.fill(os.environ['STUDIO_TEST'])
        p.locator('form button[type=submit]').last.click()
        email.wait_for(state='hidden')
    except Exception:
        raise RuntimeError('Local authentication failed') from None
    p.get_by_role('button',name=re.compile('^Create$',re.I)).first.wait_for()
    api=p.request
    root='/api/v1/workspaces'
    r=api.get(root)
    assert r.ok,r.status
    assets=root+'/'+r.json()[0]['id']+'/assets'
    record=fixture/'poster.json'
    name='Friday Print Club'
    frames=[]
    def socket(ws):
        if 'realtime' in ws.url:
            ws.on('framereceived',lambda packet:frames.append(len(packet)))
    p.on('websocket',socket)
    if install:
        data=p.evaluate("""()=>{const c=document.createElement('canvas');c.width=c.height=64;const d=c.getContext('2d');d.fillStyle='#ffab40';d.fillRect(0,0,64,64);return c.toDataURL().split(',')[1]}""")
        r=api.post(assets,data={'filename':'ochre.png','dataBase64':data},headers={'Origin':p.evaluate('location.origin')})
        assert r.ok,r.status
        asset=r.json()['id']
        p.get_by_role('button',name='Poster',exact=True).click()
        p.wait_for_url(re.compile(r'/editor/?[?].*id='))
        editor=p.evaluate('location.pathname+location.search')
        record.write_text(json.dumps([editor,asset]))
    else:
        editor,asset=json.loads(record.read_text())
        assert editor.startswith('/editor')
        p.goto(editor,wait_until='domcontentloaded')
    title=p.get_by_role('textbox',name='Design title')
    title.wait_for()
    if install:
        title.fill(name)
        with p.expect_response(lambda r:r.request.method=='PATCH' and '/v1/designs/' in r.url) as reply:
            title.press('Enter')
        assert reply.value.ok
        p.keyboard.press('Escape')
        with p.expect_response(lambda r:r.request.method=='POST' and '/snapshots' in r.url) as reply:
            p.get_by_role('button',name='Save',exact=True).click()
        assert reply.value.ok
    expect(title).to_have_value(name,timeout=30000)
    r=api.get(assets)
    assert r.ok
    found=next(a for a in r.json() if a['id']==asset)
    assert found['filename']=='ochre.png' and found['byteSize']>0
    deadline=time.monotonic()+15
    while not frames and time.monotonic()<deadline:
        p.wait_for_timeout(100)
    assert frames and max(frames)>0

def verify(page,phase,fixture,version):
    page.set_viewport_size({'width':1550,'height':930})
    try:
        run(page,phase,fixture)
    except Exception:
        print(phase,'buttons:',page.get_by_role('button').count(),'forms:',page.locator('form').count())
        if page.locator('input[type=password]').count()==0:
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,pre,code,[role=alert]')],timeout=4000)
        raise
