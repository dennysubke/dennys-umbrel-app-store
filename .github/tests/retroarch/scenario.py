import subprocess
import time
from pathlib import Path
from io import BytesIO
from PIL import Image


def screen(data):
    # Ozone scales fonts with DPI. Detect the sidebar surface, not text width.
    from PIL import ImageStat
    with Image.open(BytesIO(data)) as im:
        crop=im.crop((120,55,1320,595)) if im.size==(1440,704) else im
        gray=crop.convert('L')
        def median(x):return ImageStat.Stat(gray.crop((x,112,x+80,395))).median[0]
        if sum(gray.crop((0,0,500,425)).histogram()[160:])<1600:return None
        if not 37<=median(850)<=44:return None
        return 'main' if median(30)-median(850)>=3 else 'submenu'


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
        return subprocess.run(['docker','exec','retroarch-host','docker','exec','-u','abc',
            'denny-retroarch_web_1','pgrep','-x','retroarch'],timeout=8,capture_output=True).returncode==0
    stage='stream'
    try:
        assert until(lambda:sum(frames)>50000 and page.locator('canvas').count() and loaded(),60)
        page.mouse.move(1425,20)
        def stable(target,timeout):
            hits=0
            def match():
                nonlocal hits
                hits=hits+1 if screen(page.screenshot())==target else 0
                return hits>=3
            return until(match,timeout)
        stage='Ozone main menu'
        assert stable('main',55)
        stage='open selected submenu'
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
