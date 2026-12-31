from PIL import Image,ImageDraw
import math,random,sys
from pathlib import Path

def catalog():
    for i in range(20):
        rng=random.Random(i*63)
        w,h=rng.choice([(1160,860),(960,1100),(1400,900),(1100,1100)])
        bg,leaf,shade,center=rng.choice([('#122c29','#5ca27d','#efb656','#f25b38'),('#e2a59a','#195c51','#b93947','#ffddb4'),('#efd898','#327172','#db4642','#3f2832'),('#243357','#71968a','#ef9f85','#ffdc99'),('#b0d1cb','#2f6060','#fcede1','#fc8a47')])
        a=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(a)
        for k in range(7):
            x=rng.randint(0,w);y=rng.randint(90,h-60);s=rng.randint(65,185)
            d.line((x,y,w//2,h+30),leaf,8)
            if k<4:
                d.polygon([(x,y-s),(x+50,y),(x,y+s),(x-57,y)],leaf)
            else:
                n=rng.randrange(5,13)
                for j in range(n):
                    b=j*math.tau/n;X=x+s*.67*math.cos(b);Y=y+s*.67*math.sin(b);r=s*2.9/n
                    d.ellipse((X-r,Y-r,X+r,Y+r),shade)
                d.ellipse((x-s*.37,y-s*.37,x+s*.37,y+s*.37),center)
        ex=Image.Exif();ex[271]='Paper Garden';ex[272]='Studio';ex[34665]={36867:f'202{2+i//5}:0{i%5+1}:12 16:15:00'}
        a.save(f'pictures/Bloom-{i:02}.jpg',quality=95,exif=ex)

if __name__=='__main__':catalog()

def indexed(p,count,timeout=240):
    import time
    deadline=time.monotonic()+timeout
    while True:
        response=p.request.get('/api/database.json?limit=100&probe='+str(time.monotonic_ns()),timeout=12000)
        status=response.status
        rows=response.json().get('data',[]) if status==200 else []
        response.dispose()
        if len(rows)>=count:return rows
        if time.monotonic()>=deadline:raise AssertionError((status,len(rows)))
        time.sleep(2)


def capture(p,mode,shot):
    rows=indexed(p,12)
    print(len(rows),sorted(rows[0].keys()),p.request.get('/api/version').json().get('version'))
    def show(path,name):
        p.goto(path)
        if name=='all': p.locator('img.object-cover').first.wait_for(timeout=30000)
        p.wait_for_load_state('networkidle',timeout=20000)
        p.evaluate('Promise.allSettled([...document.images].filter(i=>i.complete).map(i=>i.decode()))')
        shot(name)
    show('/','all')
    show('/years','years')
    show('/view/'+str(rows[2]['id']),'single')
    p.keyboard.press('i')
    p.wait_for_load_state('networkidle')
    p.evaluate('new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))')
    shot('details')
    show('/similar/'+str(rows[2]['id']),'similar')
