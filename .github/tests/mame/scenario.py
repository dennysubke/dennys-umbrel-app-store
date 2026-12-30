from io import BytesIO
from PIL import Image,ImageStat
import time

def loaded(data):
    with Image.open(BytesIO(data)) as im:
        return ImageStat.Stat(im.crop((395,130,1045,560)).convert('L')).stddev[0]>18

def capture(p):
    frames=[]
    p.on('websocket',lambda ws:ws.on('framereceived',lambda data:frames.append(len(data))))
    p.goto('/')
    p.locator('canvas').first.wait_for(state='attached')
    p.mouse.move(1420,640)
    end=time.monotonic()+70
    while time.monotonic()<end:
        if sum(frames)>30000 and loaded(p.screenshot()):break
        p.wait_for_timeout(350)
    else:raise RuntimeError('No desktop content')
    def shot(name,key=None):
        if key:p.keyboard.press(key,delay=100)
        p.wait_for_timeout(850)  # let the wizard transition settle for capture
        p.screenshot(path='shots/'+name+'.png')
    p.wait_for_timeout(3000)
    shot('start')
    def click(x,y):
        p.mouse.click(x,y,delay=105);p.mouse.move(1410,661);p.wait_for_timeout(650)
    click(88,153);shot('catalog')
    p.keyboard.type('ssem',delay=130);shot('search')
    click(665,116);p.wait_for_timeout(4200);shot('favorite')
    click(1335,149);shot('history')
    click(71,335);shot('saved')
    click(575,544);shot('settings');shot('detail','Enter')
    for _ in range(3):p.keyboard.press('ArrowDown',delay=120);p.wait_for_timeout(240)
    shot('video','Enter');shot('back','Escape');shot('close','Escape')
    click(380,149);shot('software','Enter');shot('boot','Enter')
    for j in range(3):
        p.wait_for_timeout(1800);shot('run'+str(j),'Space')
    shot('machine','Tab')
