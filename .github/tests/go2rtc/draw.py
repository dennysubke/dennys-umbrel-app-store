from PIL import Image,ImageDraw
import sys,math
for i in range(12):
    im=Image.new('RGB',(960,540),'#519ad2');d=ImageDraw.Draw(im)
    for y in range(350):d.line((0,y,960,y),(80+y//2,149+y//5,206-y//7))
    d.ellipse((635,82,815,262),'#ffdf90');d.polygon([(0,193),(160,288),(198,266),(302,325),(960,332),(960,540),(0,540)],'#234d67')
    d.rectangle((0,343,960,540),'#09678c')
    for j in range(48):
        x=j*137%960;y=349+j*23%186;d.line((x,y,x+15+j%30,y),'#52adc4' if x<600 else '#efce83',3)
    d.rectangle((189,160,204,290),'#f94236');d.polygon([(166,274),(184,134),(209,134),(226,274)],'#fff0d6');d.rectangle((177,107,216,139),'#263950');d.rectangle((184,112,210,133),'#fcce5b');d.polygon([(165,109),(197,81),(227,109)],'#c93142');d.polygon([(178,178),(215,178),(220,212),(173,212)],'#c93142')
    x=476+int(69*math.sin(math.pi*i/6));d.polygon([(x-125,399),(x+112,399),(x+76,444),(x-76,444)],'#151d35');d.polygon([(x,173),(x,387),(x-115,387)],'#ff622e');d.polygon([(x+10,206),(x+99,387),(x+10,387)],'#fff9cd')
    im.save(f'{sys.argv[1]}/{i:02}.jpg',quality=93)
