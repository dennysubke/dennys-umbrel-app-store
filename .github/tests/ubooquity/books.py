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

def build(root):
    root.mkdir(exist_ok=True,parents=True)
    for k,title in enumerate(names):
        with ZipFile(root/(title+'.cbz'),'w') as z:
            for n in range(3):z.writestr('%02d.jpg'%n,paint((k+n)%12,title if n==0 else ['','Sunrise','Sundown'][n]))
            z.writestr('ComicInfo.xml','<ComicInfo><Title>'+title+'</Title><Series>Field Notes</Series><Number>'+str(k+1)+'</Number><Writer>North Pier Studio</Writer><Summary>A journey through changing light along the coast, from the first morning crossing to the last ferry home.</Summary><Year>2026</Year></ComicInfo>')

if __name__=='__main__':build(Path(sys.argv[1]))
