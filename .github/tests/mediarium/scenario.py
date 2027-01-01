import os, struct, zlib, math
from browser import launch, sync_playwright


def cover(i):
    def chunk(t,data):
        return struct.pack('>I',len(data))+t+data+struct.pack('>I',zlib.crc32(t+data))
    rows=bytearray()
    for y in range(360):
        rows.append(0)
        for x in range(240):
            v=[(x-116)**2+(y-145)**2<7400, y>abs(x-95)*2+72, (x+y)%90<34, abs(x-120)<40+32*math.sin(y/38), (x-105)**2+(y-160)**2<3200 or (x-143)**2+(y-225)**2<2100][i]
            c=[(41,58,87),(151,64,61),(27,85,80),(58,48,89),(133,68,31)][i]
            if v: c=[(235,167,113),(252,214,124),(112,200,176),(185,157,221),(249,180,106)][i]
            if y>240+20*math.cos(x/46+i): c=tuple(int(a*.51) for a in c)
            rows.extend(c)
    return bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',240,360,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')


def catalog(page,site,password,create):
    def call(method,path,**args):
        res=page.request.fetch(site+'/api/'+path,method=method,headers={'Origin':site},max_redirects=0,**args)
        print(method,path,res.status,flush=True)
        assert res.ok
        return res
    call('POST','auth/login',data=dict(username='curator',password=password))
    if create:
        call('PUT','modules',data=dict(movies=True,tv=True,ebooks=True,audiobooks=True,music=True))
        call('PUT','settings',data=dict(onboardingDone=True,torrentEnabled=False))
        for i,title in enumerate(['The Copper Moon','Peak Season','Along the Canal','Violet Thread','Two Apricots']):
            book=call('POST','books/manual',data=dict(title=title,author='Emery Bell',year=2020+i,ebook=True,audiobook=False,searchNow=False)).json()
            call('POST',f"books/{book['id']}/cover",multipart={'file':dict(name='cover.png',mimeType='image/png',buffer=cover(i))})
    assert 'The Copper Moon' in call('GET','books').text()
    page.goto(site+'/library?kind=ebook',wait_until='domcontentloaded')
    page.get_by_text('The Copper Moon',exact=False).filter(visible=True).first.wait_for()


if __name__=='__main__':
    site=os.environ['SITE']
    with sync_playwright() as pw:
        browser=launch(pw)
        page=browser.new_page(locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(site+'/') else r.abort())
        try:
            catalog(page,site,os.environ.pop('MEDIARIUM_ADMIN_PASSWORD'),True)
            for name,label in [('library',None),('modules','Media types'),('naming','File names and importing')]:
                print(name,flush=True)
                if label:
                    page.goto(site+'/settings/'+name,wait_until='domcontentloaded')
                    page.get_by_role('heading',name=label).first.wait_for()
                page.evaluate('async () => {await document.fonts.ready;await Promise.all(Array.from(document.images).filter(im=>im.getBoundingClientRect().top<innerHeight).map(im=>im.decode().catch(()=>{})))}')
                page.screenshot(path='screens/'+name+'.png', animations='disabled')
        except Exception as exc:
            import traceback
            print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
            page.screenshot(path='screens/diagnosis.png',mask=[page.locator('input,textarea')])
            raise RuntimeError('View unavailable') from None
        browser.close()
