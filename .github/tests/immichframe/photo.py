from PIL import Image,ImageDraw
import math,sys,random
random.seed(45)
im=Image.new('RGB',(2040,1230));d=ImageDraw.Draw(im)
for i in range(1230):
 c=(39,72,131) if i<720 else (42,132,147);b=(255,162,100) if i<720 else (9,46,87);f=i/720 if i<720 else (i-720)/510
 d.line((0,i,2040,i),tuple(int(a+(z-a)*f) for a,z in zip(c,b)))
d.ellipse((1230,412,1580,762),'#ffedac')
for j in range(430):
 y=random.randrange(720,1230);x=int(random.gauss(1405,45+(y-710)*.45));d.line((x,y,x+random.randint(6,84),y),random.choice(['#fdd383','#f49363','#7ac6b9']),random.randint(1,5))
for x,y in [(852,500),(940,433),(1020,451),(1770,340)]:
 d.line((x-30,y,x-9,y+6,x,y+14,x+12,y+5,x+30,y+1),'#222949',5)
d.polygon([(2040,548),(1790,622),(1763,670),(1515,722),(2040,722)],'#675173')
d.polygon([(0,630),(390,715),(698,694),(830,800),(1290,920),(1010,975),(0,990)],'#453455')
for k in range(4):
 y=340+k*95;w=53+8*k;d.polygon([(580-w,y),(580+w,y),(588+w,y+95),(572-w,y+95)],['#ffecd3','#d45041'][k%2]);d.polygon([(580-w,y),(564,y),(556,y+95),(572-w,y+95)],['#ad8888','#942841'][k%2]);d.rectangle((591,y+34,605,y+60),'#273357')
d.rectangle((527,262,633,337),'#1d284a');d.rectangle((535,273,623,315),'#ffbd50');d.ellipse((555,272,596,313),'#fff4be');d.polygon([(504,262),(580,191),(655,262)],'#962947');d.rectangle((577,154,583,205),'#182542');d.rectangle((504,324,656,346),'#202850')
d.polygon([(0,740),(425,705),(813,792),(1018,948),(738,1038),(905,1110),(952,1230),(0,1230)],'#19223f');d.polygon([(0,700),(420,688),(788,763),(483,749),(0,876)],'#de7743')
im.save(sys.stdout.buffer,'PNG')
