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
    shot('start')
    for index,key in enumerate(['Alt+n','Alt+n','y','Alt+n','y','Alt+n','Alt+n','Alt+n','Alt+n','Alt+n','Alt+f','Alt+t']):
        p.keyboard.press(key,delay=105)
        p.wait_for_timeout(650)
    shot('editor','c')
    p.keyboard.press('Escape')
    shot('settings','Alt+s')
    p.keyboard.press('Escape')
    p.keyboard.press('Alt+t')
    shot('controller','t')
