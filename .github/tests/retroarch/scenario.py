import subprocess,time
from pathlib import Path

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
            'denny-retroarch_web_1','pidof','retroarch'],timeout=8,capture_output=True).returncode==0
    stage='stream'
    try:
        assert until(lambda:sum(frames)>50000 and page.locator('canvas').count() and loaded(),60)
        page.mouse.move(1410,690)
        def view(name,*keys):
            nonlocal stage
            stage=name
            for key in keys:
                before=sum(frames)
                page.keyboard.press(key,delay=125)
                assert until(lambda:sum(frames)>before,8),key
            assert until(lambda:len(frames)>8,12)
            page.wait_for_timeout(850) # allow Ozone transition to finish
            return page.screenshot()
        home=view('home')
        settings=view('settings','ArrowLeft','ArrowDown')
        assert home!=settings and loaded()
        video=view('video','ArrowRight','Enter')
        assert settings!=video and loaded()
        if phase=='install':
            Path('shots').mkdir(exist_ok=True)
            for k,b in [('home',home),('settings',settings),('video',video),('back',view('back','Backspace')),('audio',view('audio','ArrowDown','Enter'))]:
                Path('shots',k+'.png').write_bytes(b)
    except Exception:
        print(phase,stage,len(frames),sum(frames))
        if frames and page.locator('canvas').count() and not page.locator('input[type=password]').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',clip={'x':120,'y':55,'width':1200,'height':540})
        raise
