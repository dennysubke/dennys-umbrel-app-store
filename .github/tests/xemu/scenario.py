from PIL import Image
from io import BytesIO
from pathlib import Path
import time


def state(data):
    im=Image.open(BytesIO(data)).convert('RGB')
    def green(box):return sum(g>90 and g>r+35 and g>b+40 for r,g,b in im.crop(box).getdata())
    if green((860,125,1110,222))>1300:return 'ram'
    if green((320,354,547,405))>3400:
        return 'selected' if sum(r>90 and r>2*g for r,g,b in im.crop((565,55,979,100)).getdata())>50 else 'system'
    if green((600,265,835,361))>300:return 'start'
    return 'loading'


def verify(page,phase,fixture,version):
    page.set_viewport_size({'width':1440,'height':704})
    assert page.goto('/').ok
    page.locator('canvas').first.wait_for(state='attached')
    page.mouse.move(1190,605)
    def wait(stage):
        end=time.monotonic()+65
        while time.monotonic()<end:
            data=page.screenshot()
            if stage==state(data):return
            if stage=='window' and Image.open(BytesIO(data)).convert('L').crop((80,6,460,24)).getextrema()[0]>165:return
            page.wait_for_timeout(390)
        print(phase,stage,state(data))
        if not page.locator('input').count():
            Path('diagnostics').mkdir(exist_ok=True)
            Path('diagnostics/panes.png').write_bytes(data)
        raise AssertionError(stage)
    if phase=='install':
        for stage,x,y in [('start',726,462),('system',1050,143),('ram',965,202),('selected',1420,14)]:
            wait(stage)
            page.mouse.click(x,y,delay=125)
            page.mouse.move(1190,605)
            page.wait_for_timeout(450)
    else:wait('window')
