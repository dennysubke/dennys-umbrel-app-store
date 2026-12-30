import subprocess
import time
from pathlib import Path


# Run inside the disposable app as its unprivileged user. Only report state labels.
PROBE = r"""
import os, sys, sqlite3
from pathlib import Path
from gi.repository import Gio, GLib
for p in Path('/proc').glob('[0-9]*/cmdline'):
    try:
        args=p.read_bytes().split(b'\0')[:2]
        if not any(x.endswith(b'/lollypop') for x in args): continue
        for pair in p.with_name('environ').read_bytes().split(b'\0'):
            k,_,v=pair.partition(b'=')
            if k in (b'DBUS_SESSION_BUS_ADDRESS',b'XDG_RUNTIME_DIR',b'XDG_DATA_HOME',b'XDG_CONFIG_HOME',b'HOME'):
                os.environ[k.decode()]=v.decode()
        break
    except OSError: continue
else: print('starting');sys.exit(0)
db=Path(GLib.get_user_data_dir())/'lollypop/lollypop.db'
if not db.is_file(): print('no-db');sys.exit(0)
con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
tracks=con.execute('select uri from tracks where duration>0 and uri like ?',('%/Music/%',)).fetchall()
if len(tracks)<8: print('tracks',len(tracks),'music-default',GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_MUSIC)=='/config/Music');sys.exit(0)
bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
name='org.mpris.MediaPlayer2.Lollypop'
path='/org/mpris/MediaPlayer2'
iface='org.mpris.MediaPlayer2.Player'
if sys.argv[1]=='play':
    bus.call_sync(name,path,iface,'OpenUri',GLib.Variant('(s)',(tracks[0][0],)),None,0,5000,None)
status=bus.call_sync(name,path,'org.freedesktop.DBus.Properties','Get',GLib.Variant('(ss)',(iface,'PlaybackStatus')),None,0,5000,None)
print('indexed',status.unpack()[0])
"""


def verify(page,phase,fixture,version):
    def probe(action):
        proc=subprocess.run(['docker','exec','lollypop-host','docker','exec','-u','abc','denny-lollypop_web_1','python3','-c',PROBE,action],capture_output=True,timeout=14,text=True)
        if proc.returncode:
            print('Probe failure type:',proc.stderr.splitlines()[-1].split(':')[0][:35] if proc.stderr else 'unknown')
            raise AssertionError('session probe')
        return proc.stdout.strip()
    frames=[]
    page.set_viewport_size({'width':1440,'height':704})
    page.on('websocket',lambda ws:ws.on('framereceived',lambda data:frames.append(len(data))))
    page.goto('/')
    stage='stream'
    try:
        until=time.monotonic()+50
        while sum(frames)<16000 and time.monotonic()<until: page.wait_for_timeout(350)
        assert sum(frames)>=16000 and page.locator('canvas').count()
        stage='index'
        for attempt in range(35):
            result=probe('status')
            if result.startswith('indexed'):break
            if attempt in (5,20):
                print('Library state',result)
                page.keyboard.press('Control+u')
            page.wait_for_timeout(1100)
        assert result.startswith('indexed'),result
        stage='play'
        probe('play')
        for _ in range(20):
            if probe('status')=='indexed Playing': break
            page.wait_for_timeout(650)
        else: raise AssertionError('No playback')
    except Exception:
        print(phase,stage,len(frames),sum(frames))
        if frames and page.locator('canvas').count() and not page.locator('input[type=password]').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',clip={'x':0,'y':60,'width':1440,'height':510})
        raise
    if phase=='install':
        def snap(label):
            page.mouse.move(900,690)
            page.wait_for_timeout(1900)
            page.screenshot(path=f'shots/{label}.png')
        page.mouse.click(939,74)
        page.mouse.click(94,235)
        snap('home')
        page.keyboard.press('Control+f')
        page.wait_for_timeout(600)
        page.keyboard.type('Valley',delay=120)
        snap('search')
        page.keyboard.press('Escape')
        page.keyboard.press('Control+,')
        snap('preferences')
        page.keyboard.press('Escape')
        page.keyboard.press('Control+p')
        snap('party')
