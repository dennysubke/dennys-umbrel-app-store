from PIL import Image,ImageDraw
import math,sys
base=Image.new('RGB',(960,540));d=ImageDraw.Draw(base)
for i in range(540):
 t=min(1,i/360);d.line((0,i,960,i),(int(49+204*t),int(120+75*t),int(180-44*t)))
d.ellipse((655,110,797,252),'#ffedb2')
for j,c in enumerate(['#c68078','#9b5266','#593854','#322746']):
 points=[(x,300+j*60+44*math.sin(x/135+j*5)+23*math.cos(x/57-j)+6*math.cos(x/12)) for x in range(0,965,4)]
 d.polygon(points+[(960,540),(0,540)],c)
for i in range(144):
 im=base.copy();d=ImageDraw.Draw(im);x=285+i*2;y=165-int(30*math.sin(i/34))
 d.line([(x-26,y+79),(x-12,y+121),(x+12,y+121),(x+26,y+79)],'#45293e',3)
 d.rectangle((x-14,y+116,x+14,y+134),'#693446');d.rectangle((x-15,y+116,x+15,y+120),'#f8ba67')
 for w,c in [(88,'#9f202e'),(70,'#ffe6a5'),(49,'#e4452f'),(24,'#ffd472')]:
  d.ellipse((x-w,y-90,x+w,y+78),c);d.polygon([(x-w,y+2),(x+w,y+2),(x+w//5,y+94),(x-w//5,y+94)],c)
 sys.stdout.buffer.write(im.tobytes())
