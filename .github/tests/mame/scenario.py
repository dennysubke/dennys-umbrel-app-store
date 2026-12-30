from PIL import Image
from io import BytesIO
from pathlib import Path
import time


def matches(data,stage):
    im=Image.open(BytesIO(data)).convert('RGB')
    def letters(box):return sum(im.convert('L').crop(box).histogram()[120:])
    if letters((8,135,205,485))<3000:return False
    if stage=='menu':return True
    if letters((240,132,650,293))<2800:return False
    if stage=='catalog':return True
    if letters((600,65,834,97))<510 or letters((225,145,920,177))<1300:return False
    if stage=='search':return True
    return sum(r>150 and g>150 and b<100 for r,g,b in im.crop((2,580,80,659)).getdata())>85


def verify(page,phase,fixture,version):
    page.set_viewport_size({'width':1440,'height':704})
    assert page.goto('/').ok
    page.locator('canvas').first.wait_for(state='attached')
    page.mouse.move(1190,605)
    def wait(stage):
        end=time.monotonic()+65
        while time.monotonic()<end:
            data=page.screenshot()
            if matches(data,stage):return
            page.wait_for_timeout(380)
        print(phase,stage)
        if not page.locator('input').count():
            Path('diagnostics').mkdir(exist_ok=True)
            Path('diagnostics/panes.png').write_bytes(data)
        raise AssertionError(stage)
    wait('menu')
    if phase=='install':
        page.mouse.click(88,153,delay=125)
        wait('catalog')
        page.keyboard.type('ssem',delay=130)
        wait('search')
        page.mouse.click(665,116,delay=125)
        page.mouse.move(1410,661)
        wait('favorite')
