from pathlib import Path
from io import BytesIO
from PIL import Image
import time
import subprocess


def state(data):
    im=Image.open(BytesIO(data)).convert('L')
    def bright(rect):return sum(im.crop(rect).histogram()[115:])
    if bright((409,141,1030,167))>11000 and bright((410,548,720,584))>120:return 'chooser'
    if bright((20,40,120,165))>4400:return 'wizard'
    if bright((600,200,865,425))>3000:
        return 'tools' if bright((185,100,341,201))>550 else 'library'
    if bright((563,37,610,68))>36 and bright((5,30,160,63))>120:return 'editor'
    return 'loading'


def verify(page,phase,fixture,version):
    page.set_viewport_size({'width':1440,'height':704})
    stage='stream'
    def wait(test,limit=20):
        end=time.monotonic()+limit
        while time.monotonic()<end:
            if test():return
            page.wait_for_timeout(360)
        raise AssertionError(stage)
    def screen(name):return state(page.screenshot())==name
    def send(key):
        page.keyboard.press(key,delay=105)
        page.wait_for_timeout(650)  # Qt modal transitions, bounded by stage checks
    def saved():
        data=subprocess.run(['docker','exec','duckstation-host','docker','exec','-u','abc',
            'denny-duckstation_web_1','cat','/config/Harbor.mcd'],capture_output=True,timeout=10).stdout
        return len(data)==131072 and data[:2]==b'MC' and data[127]==(77^67)
    try:
        page.goto('/')
        page.locator('canvas').first.wait_for(state='attached')
        page.mouse.move(1420,640)
        if phase=='install':
            stage='first launch'
            wait(lambda:screen('wizard'),70)
            assert not saved()
            for key in ['Alt+n','Alt+n','y','Alt+n','y','Alt+n','Alt+n','Alt+n','Alt+n','Alt+n','Alt+f']:send(key)
        stage='library'
        wait(lambda:screen('library'),70)
        stage='tools'
        send('Alt+t')
        wait(lambda:screen('tools'))
        send('c')
        stage='editor'
        wait(lambda:screen('editor'))
        if phase=='install':
            stage='format card'
            page.mouse.click(590,54,delay=110)
            wait(lambda:screen('chooser'))
            page.keyboard.type('/config/Harbor.mcd',delay=100)
            send('Enter')
        stage='verify card'
        wait(saved)
    except Exception:
        print(phase,stage,state(page.screenshot()))
        if page.locator('canvas').count() and not page.locator('input[type=password]').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png')
        raise
