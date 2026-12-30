"""Original, silent dual-screen colour chart. No firmware, game data or logos."""
from struct import pack,pack_into
from pathlib import Path
import sys

def chart():
    ram=0x02000000
    # ARM9 direct-boot display diagnostic. Each instruction loads its literal
    # from a pool just before the two RGB555 test images.
    words=[]
    pool=[]
    def load(register,value):
        delta=512 + 4*len(pool) - (4*len(words)+8)
        assert 0 < delta < 4096
        words.append(0xE59F0000 | register<<12 | delta)
        pool.append(value)
    def store(addr,value,opcode):
        load(0,addr);load(1,value);words.append(opcode)
    store(0x04000304,0x8203,0xe1c010b0)  # LCD and both 2D engines
    store(0x04000240,0x81,0xe5c01000)  # A, main background
    store(0x04000242,0x84,0xe5c01000)  # C, sub background
    for n in range(2):
        offset=0x1000*n
        store(0x04000000+offset,0x10405,0xe5801000)
        store(0x0400000c+offset,0x4084,0xe1c010b0)
        store(0x04000020+offset,256,0xe5801000)
        store(0x04000024+offset,256<<16,0xe5801000)
        load(0,ram+1024+n*98304);load(1,0x06000000+n*0x200000);load(2,24576)
        # Copy a 256x192 image, one pair of pixels per iteration.
        words.extend([0xe4903004,0xe4813004,0xe2522001,0x1afffffb])
    words.append(0xeafffffe)
    def table(seq): return b''.join(pack('<I',w) for w in seq).ljust(512,b'\0')
    code=bytearray(table(words)+table(pool))
    for y in range(384):
        for x in range(256):
            c=(5,9+y//24,26) if y<192 else (4,20-(y-192)//19,21)
            if (x-163)**2+(y-107)**2<45**2: c=(31,24,12)
            if y>=139+abs(78-x)*0.43 and y<192: c=(13,9,23)
            if y>=162+abs(184-x)*0.31 and y<192: c=(6,6,16)
            if y>=192 and abs(x-163)<12+(y-192)*0.33 and y%14<5: c=(30,16,11)
            if y>240+abs(20-x)*0.82: c=(3,7,13)
            if y>319+abs(240-x)*0.42: c=(7,5,16)
            r,g,b=c
            code.extend(pack('<H',0x8000|r|g<<5|b<<10))
    image=bytearray(262144)
    image[:16]=b'TWILIGHT    ####'
    image[20]=1
    pack_into('<4I',image,32,4096,ram,ram,len(code))
    pack_into('<4I',image,48,2048,0x03800000,0x03800000,4)
    pack_into('<2I',image,128,len(image),4096)
    pack_into('<I',image,2048,0xeafffffe)
    image[4096:4096+len(code)]=code
    return image

if __name__=='__main__': Path(sys.argv[1]).write_bytes(chart())

import subprocess
import time
from pathlib import Path


def verify(page,phase,fixture,version):
    frames=[]
    page.set_viewport_size({'width':1440,'height':704})
    page.on('websocket', lambda ws: ws.on('framereceived',lambda data:frames.append(len(data))))
    page.goto('/')
    def exists():
        return subprocess.run(['docker','exec','melonds-host','docker','exec','-u','abc',
            'denny-melonds_web_1','test','-s','/exchange/twilight.ml1'],timeout=8,capture_output=True).returncode==0
    def until(check,seconds):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            if check():return True
            page.wait_for_timeout(450)
        return False
    def update(key):
        before=len(frames)
        page.keyboard.press(key)
        assert until(lambda:len(frames)>before,8),key
        page.wait_for_timeout(550)
    stage='stream'
    try:
        assert until(lambda:sum(frames)>20000 and page.locator('canvas').count(),45)
        page.mouse.move(800,615)
        stage='load'
        if phase=='install': assert not exists()
        else: assert exists()
        update('Control+o')
        page.keyboard.type('/exchange/twilight.nds',delay=110)
        update('Enter')
        stage='save'
        if phase=='install':
            for _ in range(3):
                page.keyboard.press('Shift+F1')
                if until(exists,4):break
            assert exists()
        else:
            update('F1')
    except Exception:
        print(phase,stage,len(frames),sum(frames))
        if frames and page.locator('canvas').count() and not page.locator('input[type=password]').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',clip={'x':120,'y':55,'width':1200,'height':540})
        raise
    if phase=='install':
        def snap(name):
            page.wait_for_timeout(1350)
            page.screenshot(path=f'shots/{name}.png')
        page.wait_for_timeout(3000)
        snap('chart')
        for name,offset in [('input',1),('video',2),('emulation',0)]:
            page.mouse.click(168,42)
            page.wait_for_timeout(500)
            for key in ['Home']+['ArrowDown']*offset+['Enter']:
                page.keyboard.press(key)
                page.wait_for_timeout(200)
            snap(name)
            page.keyboard.press('Escape')
            page.keyboard.press('Escape')
            page.wait_for_timeout(550)
