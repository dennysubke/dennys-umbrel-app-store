import sys,math,random
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
movies=['Cloud Atlas Bay','Tidal Light','Quiet Meridian','Signal Peak','Planet Indigo','Winter Coast','Moon Ferry','The Last Kite']
for i,title in enumerate(movies):
    root=Path(sys.argv[1])/title;root.mkdir(parents=True,exist_ok=True)
    random.seed(i+3)
    base=random.randrange(40,120),random.randrange(35,120),random.randrange(65,150)
    for w,h,name in [(600,900,'poster'),(1280,720,'backdrop')]:
        pic=Image.new('RGB',(w,h));d=ImageDraw.Draw(pic)
        for y in range(h):d.line((0,y,w,y),tuple(int(a+(b-a)*y/h) for a,b in zip(base,(255,194,115))))
        x=random.randrange(w//5,w*4//5);y=random.randrange(h//3,h//2);r=random.randrange(60,145);d.ellipse((x-r,y-r,x+r,y+r),'#ffe3bd')
        for j in range(5):
            yy=h*(0.52+j*.092);d.polygon([(0,h)]+[(k,yy+math.sin(k/83+i+j)*44+random.uniform(-32,32)) for k in range(0,w+50,45)]+[(w,h)],tuple(int((1-j*.21)*a) for a in base))
        if name=='poster':
            font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',52)
            for k,word in enumerate(title.upper().split()):d.text((36,45+k*60),word,'white',font)
        pic.save(root/(name+'.jpg'),quality=94)
    (root/(title+'.nfo')).write_text(f'<movie><title>{title}</title><plot>A quiet trip through a landscape of paper mountains.</plot><year>2025</year><genre>Travel</genre></movie>')
