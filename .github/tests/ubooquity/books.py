"""Draw original covers and pages for local test archives."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import math,sys

names=['Amber Sea','Blue Hour','Crater Lake','Dune Atlas','Echo Ridge','Far Beacon','Green Moon','Harbor Sky','Ice Fields','Juniper','Kite Fleet','Lost Coast']
palette=['ca502b','202957','135869','9c3841','382e53','164465','04635c','3c578a','116a87','16534b','733b65','266270']

def paint(k,title):
    im=Image.new('RGB',(640,920),'#'+palette[k]);d=ImageDraw.Draw(im)
    def text(y,s,size):d.text((320,y),s,font=ImageFont.load_default(size=size),fill='#fff5cd',anchor='mm')
    text(64,'F I E L D    N O T E S     /     %02d'%(k+1),22)
    text(155,title,78)
    x=155+k*137%340;y=340+k*67%230;r=85+k*3
    d.ellipse((x-r,y-r,x+r,y+r),['#ffd281','#f69884','#faf0cb'][k%3])
    for layer,color in enumerate(['#ff9461','#cb5152','#493154','#101d37'] if k%2==0 else ['#61c2c2','#3391aa','#255073','#101732']):
        pts=[(a,int(520+layer*81+65*math.sin(a/(60+k*4)+layer+k)+16*math.cos(a/25+k))) for a in range(641)]
        d.polygon(pts+[(640,920),(0,920)],color)
    for j in range(4):
        a=(k*85+61*j)%480+40;b=285+j*23
        d.line((a-22,b-9,a,b,a+14,b-11),'#fffada',4)
    text(864,'THE COASTAL SKETCHBOOKS',22)
    stream=BytesIO();im.save(stream,'JPEG',quality=94);return stream.getvalue()

def spread():
    im=Image.new('RGB',(1400,680),'#fff2d6');d=ImageDraw.Draw(im)
    for x,w,sky,sea,sun,h in [(20,540,'#f8885d','#326a7c','#ffefb2',223),(578,344,'#764a74','#303653','#ffaf6d',320),(940,440,'#1c3550','#10767b','#77d2c2',165)]:
        d.rectangle((x,20,x+w,660),sky)
        mid=x+w//2
        d.ellipse((mid-90,h-90,mid+90,h+90),sun)
        for k in range(10):
            yy=385+k*24
            pts=[(x+j,yy+math.sin(j/48+k)*13) for j in range(w)]
            d.polygon(pts+[(x+w,660),(x,660)],sea if k%2==0 else '#163555')
            d.line((mid-89+k*8,yy+6,mid+60-k*4,yy+6),sun,5)
    d.polygon([(20,376),(156,329),(295,419),(20,551)],'#213041')
    d.polygon([(84,365),(115,198),(157,198),(184,365)],'#fff0d9')
    d.rectangle((106,189,167,210),'#152a41');d.rectangle((118,158,155,190),'#ffe878');d.polygon([(103,158),(137,128),(170,158)],'#192a41')
    d.polygon([(1031,368),(1175,368),(1146,409),(1060,409)],'#35273f');d.polygon([(1103,244),(1103,355),(1036,355)],'#fff3bd');d.polygon([(1110,286),(1166,355),(1110,355)],'#fda269')
    for x,y,title in [(43,44,'At first light.'),(598,550,'Across the bay.'),(968,43,'Home by nightfall.')]:
        f=ImageFont.load_default(size=25);d.rectangle((x,y,x+f.getlength(title)+26,y+54),'#fff2d6');d.text((x+12,y+10),title,font=f,fill='#202840')
    stream=BytesIO();im.save(stream,'JPEG',quality=95);return stream.getvalue()

def build(root):
    root.mkdir(exist_ok=True,parents=True)
    for k,title in enumerate(names):
        with ZipFile(root/(title+'.cbz'),'w') as z:
            for n in range(3):z.writestr('%02d.jpg'%n,spread() if n==1 else paint((k+n)%12,title if n==0 else ['','Sunrise','Sundown'][n]))
            z.writestr('ComicInfo.xml','<ComicInfo><Title>'+title+'</Title><Series>Field Notes</Series><Number>'+str(k+1)+'</Number><Writer>North Pier Studio</Writer><Summary>A journey through changing light along the coast, from the first morning crossing to the last ferry home.</Summary><Year>2026</Year></ComicInfo>')

if __name__=='__main__':build(Path(sys.argv[1]))
