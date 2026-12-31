from PIL import Image,ImageDraw
import sys,math
for i in range(12):
    im=Image.new('RGB',(960,640),'#83d8e6');d=ImageDraw.Draw(im)
    d.ellipse((657,53,791,187),'#fff4c9');d.polygon([(0,364),(196,113),(380,280),(519,177),(855,360),(959,290),(960,500),(0,500)],'#448797')
    d.polygon([(112,221),(196,113),(290,198),(215,181),(193,211),(172,178)],'#fffada')
    d.ellipse((-380,320,1350,930),'#5c9654');d.ellipse((165,369,1518,1011),'#a6ca70')
    d.rectangle((217,320,499,517),'#bd5335');d.polygon([(168,337),(356,208),(548,337)],'#263856')
    d.rectangle((325,399,395,517),'#744333');d.rectangle((245,376,290,425),'#ffdf79');d.rectangle((421,376,469,425),'#ffdf79')
    for x,y in [(115,489),(572,385),(869,470)]:
        d.rectangle((x-7,y-190,x+7,y),'#463730');d.polygon([(x-77,y-40),(x,y-240),(x+77,y-40)],'#125450')
    y=438+int(60*math.cos(i*math.pi/6));x=700+int(52*math.sin(i*math.pi/6));d.ellipse((x-58,y-58,x+58,y+58),'#fa6428');d.ellipse((x-36,y-42,x-16,y-22),'#ffe896')
    im.save(sys.argv[1]+'/%02d.jpg'%i,quality=94)
