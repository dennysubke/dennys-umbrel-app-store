import subprocess
import time
from pathlib import Path


def verify(page, phase, fixture, version):
    frames = []
    def until(check, label, timeout=35):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if check():
                return
            page.wait_for_timeout(350)
        raise AssertionError(label)

    def compare():
        return subprocess.run(['docker','exec','filezilla-host','docker','exec','-u','abc',
            'denny-filezilla_web_1','cmp','-s','/exchange/proof.txt','/config/Transfer/proof.txt'],
            timeout=8, capture_output=True).returncode == 0

    def field(x, y, value):
        page.mouse.click(x,y)
        page.keyboard.press('Control+a')
        page.keyboard.type(value,delay=125)

    try:
        page.set_viewport_size({'width':1440,'height':704})
        page.on('websocket', lambda ws: ws.on('framereceived', lambda data: frames.append(len(data))))
        page.goto('/')
        until(lambda: sum(frames)>16000 and page.locator('canvas').count()>0, 'desktop stream')
        page.mouse.move(655,336)
        if phase == 'install':
            # Selkies exposes a single pixel surface, not DOM controls. Coordinates
            # are for the pinned GTK build at 1440x704. Allow the welcome dialog to settle.
            page.wait_for_timeout(12000)
            page.keyboard.press('Escape')
            page.wait_for_timeout(1000)
            field(245,276,'/exchange')
            page.keyboard.press('Enter')
            page.wait_for_timeout(1000)
            field(105,131,'127.0.0.1')
            field(660,131,'2121')
            page.mouse.click(767,130)
            page.wait_for_timeout(2400)
            page.keyboard.press('Enter')
            page.wait_for_timeout(4200)
            page.mouse.dblclick(52,511,delay=85)
        until(compare, 'FileZilla GUI upload and persisted bytes')
    except Exception:
        print('FileZilla failure',phase,'stream frames',len(frames),'bytes',sum(frames))
        if frames and page.locator('canvas').count() and not page.locator('input[type=password]').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',clip={'x':0,'y':305,'width':1440,'height':245})
        raise
