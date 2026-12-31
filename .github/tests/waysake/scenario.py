from PIL import Image,ImageDraw,TiffImagePlugin
import random,io,os

def postcard(i,x,y):
    rng=random.Random(i)
    sky,far,mid,near,sun=[('#fbce82','#dc7650','#974c46','#362b49','#ffebbd'),('#97e4ed','#53b3bf','#176487','#12374a','#ffde7f'),('#e59b99','#945c83','#484268','#1e213d','#ffcd8e'),('#bcdabd','#70a798','#307074','#163a47','#fff2c4')][i%4]
    a=Image.new('RGB',(960,700),sky);d=ImageDraw.Draw(a)
    u=rng.randint(100,820);v=rng.randint(95,295);r=rng.randint(50,103)
    d.ellipse((u-r,v-r,u+r,v+r),sun)
    for j,c in enumerate([far,mid,near]):
        pts=[(x,rng.randint(180,420)+j*115) for x in range(0,1081,120)]
        d.polygon(pts+[(1100,700),(0,700)],c)
    if i%3==0:
        d.rectangle((0,470,960,700),mid)
        for k in range(75):
            X,Y=rng.randrange(960),rng.randrange(470,700);d.line((X,Y,X+rng.randrange(12,104),Y),rng.choice([far,sky,near]),3)
        d.polygon([(500,507),(596,507),(596,346)],sun);d.polygon([(606,507),(682,507),(606,407)],sky);d.polygon([(475,520),(698,520),(667,548),(503,548)],near)
    elif i%3==1:
        for k in range(11):
            h=rng.randint(293,612);X=k*90;d.rectangle((X,h,X+93,700),rng.choice([sun,far,sky]));d.polygon([(X-5,h),(X+45,h-63),(X+101,h)],near)
            for yy in range(h+22,664,70):d.rectangle((X+28,yy,X+54,yy+40),mid)
    else:
        for k in range(19):
            X=rng.randint(0,960);v=rng.randint(233,590);d.polygon([(X,v),(X-68,692),(X+70,692)],near)
    ex=Image.Exif();ex[306]=f'2025:{i//4+1:02d}:{1+i%4:02d} 11:15:00';ex[271]='Studio'
    def deg(n):return (TiffImagePlugin.IFDRational(int(abs(n))),TiffImagePlugin.IFDRational(round(abs(n)%1*60)),TiffImagePlugin.IFDRational(0))
    ex[34853]={1:'N',2:deg(x),3:'W' if y<0 else 'E',4:deg(y)}
    buf=io.BytesIO();a.save(buf,'JPEG',quality=94,exif=ex);return buf.getvalue()


def capture(p,mode,shot):
    p.locator('input[type=password]').wait_for()
    shot('login')
    p.locator('input[type=password]').fill(os.environ['WAYSAKE_PASSWORD'])
    p.locator('button[type=submit]').click()
    profile=p.locator('.picker__person').filter(has_text='Alex')
    profile.wait_for()
    shot('profiles')
    with p.expect_response(lambda r:r.url.endswith('/api/me') and r.request.method=='POST') as me: profile.click()
    assert me.value.ok
    batch=p.request.post('/api/imports').json()['id']
    for i in range(24):
        x,y=[(52.37,4.90),(38.72,-9.14),(64.14,-21.94),(41.90,12.49),(35.68,139.69),(48.86,2.35)][i//4]
        res=p.request.post('/api/media?import='+str(batch),multipart={'lat':str(x),'lon':str(y),'takenAtLocal':f'2025-{i//4+1:02d}-{1+i%4:02d}T11:15:00','file':{'name':f'print-{i}.jpg','mimeType':'image/jpeg','buffer':postcard(i,x,y)}})
        assert res.status==201,res.status
    assert p.request.post(f'/api/imports/{batch}/confirm').ok
    print('trips',len(p.request.get('/api/trips').json()))
    for name in ['photos','voyages','stats','pays','jeu','carnet','']:
        p.goto('/'+name)
        p.locator('nav').first.wait_for(state='attached',timeout=9000)
        p.wait_for_load_state('networkidle')
        p.evaluate('Promise.allSettled([...document.images].filter(i=>i.loading!=="lazy").map(i=>i.decode()))')
        shot(name or 'globe')
