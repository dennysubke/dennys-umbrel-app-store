import subprocess
import time
from pathlib import Path
from io import BytesIO
from PIL import Image


def screen(data):
    with Image.open(BytesIO(data)) as im:
        def bright(box):return sum(im.crop(box).convert('L').histogram()[160:])
        if bright((0,25,230,100))<600 or bright((25,140,250,465))<850:return None
        return 'main' if bright((295,140,580,465))>1300 else 'submenu'



def verify(page,phase,fixture,version):
    frames=[]
    page.set_viewport_size({'width':1440,'height':704})
    page.on('websocket', lambda ws: ws.on('framereceived',lambda data:frames.append(len(data))))
    page.goto('/')
    def until(check,seconds):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            if check():return True
            page.wait_for_timeout(350)
        return False
    def loaded():
        return subprocess.run(['docker','exec','-u','abc',
            'denny-retroarch_web_1','pgrep','-x','retroarch'],timeout=8,capture_output=True).returncode==0
    stage='stream'
    try:
        assert until(lambda:sum(frames)>50000 and page.locator('canvas').count() and loaded(),60)
        page.mouse.move(1410,690)
        def stable(target,timeout):
            hits=0
            def match():
                nonlocal hits
                hits=hits+1 if screen(page.screenshot())==target else 0
                return hits>=3
            return until(match,timeout)
        stage='Ozone main menu'
        assert stable('main',55)
        stage='Load Core'
        for key in ('Enter','x','Enter'):
            if screen(page.screenshot())!='main':break
            page.keyboard.press(key,delay=240)
            if stable('submenu',5):break
        assert stable('submenu',10) and loaded()
        stage='return to main menu'
        for key in ('Backspace','z','Backspace'):
            if screen(page.screenshot())!='submenu':break
            page.keyboard.press(key,delay=240)
            if stable('main',5):break
        assert stable('main',10) and loaded()
    except Exception:
        print(phase,stage,len(frames),sum(frames))
        if frames and page.locator('canvas').count() and not page.locator('input[type=password]').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',clip={'x':120,'y':55,'width':1200,'height':540})
        raise

if __name__=='__main__':
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        p=browser.new_page(base_url='http://127.0.0.1:39101')
        verify(p,'display',None,'1.22.2')
        browser.close()
