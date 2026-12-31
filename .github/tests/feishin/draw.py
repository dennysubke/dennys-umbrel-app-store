from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys,math
library=Path(sys.argv[1])
for j,title in enumerate(['After Rain','Amber Road','Blue Comet','Cedar House','Drift Glass','Fern Island','First Light','High Desert','Night Ferry','Quiet Shore','Silver Loom','Wind Atlas']):
    out=library/title;out.mkdir()
    im=Image.new('RGB',(480,480),['#255181','#cc572c','#29264a','#46624f','#386f75','#d5a25c','#6263a5','#af4542','#193b62','#415066','#77526c','#187764'][j]);d=ImageDraw.Draw(im)
    x=113+j*163%250;y=130+j*31%100;r=65+j*7%58
    d.ellipse((x-r,y-r,x+r,y+r),['#faf0c8','#f4bd63','#df5f55'][j%3]);
    for i,c in enumerate(['#ffcc7b','#f17e54','#be4655','#303151','#122746']):
        d.polygon([(k,210+40*i+62*math.sin(k/(53+j*6)+i+j*7)) for k in range(481)]+[(480,480),(0,480)],c)
    d.text((24,414),title,fill='#ffedd2',font=ImageFont.load_default(size=34));im.save(out/'cover.jpg',quality=94)
