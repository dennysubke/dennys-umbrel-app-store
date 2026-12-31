import sys,time
from io import BytesIO
from PIL import Image

def camera(p,pw,phase):
    api=p.request
    result=api.post('/login/',data={'username':'admin','password':pw})
    assert result.ok and result.json().get('user')=='admin'
    if phase=='install':
        response=api.post('/config/add/',data={'proto':'netcam','scheme':'mjpeg','host':sys.stdin.readline().strip(),'port':'17982','path':'/stream','username':'','password':''})
        assert response.ok and not response.json().get('error')
    config=api.get('/config/1/get/').json()
    assert config['name']=='Camera1'
    frames=set()
    for _ in range(60):
        r=api.get('/picture/1/current/?_='+str(time.time_ns()),timeout=20000)
        if r.ok and r.body().startswith(b'\xff\xd8'):
            im=Image.open(BytesIO(r.body())).convert('RGB')
            pix=im.resize((96,64));sky=pix.getpixel((40,9))
            points=[x for y in range(30,58) for x in range(60,85) if pix.getpixel((x,y))[0]>210 and pix.getpixel((x,y))[1]<151]
            if sky[2]>155 and sky[0]<180 and len(points)>20:
                frames.add(round(sum(points)/len(points)))
                if len(frames)>=2:return
        time.sleep(.65)
    raise RuntimeError('No movement in the test pattern')

def verify(p,phase,fixture,version):
    from pathlib import Path
    pw=sys.stdin.readline().strip()
    assert pw
    try:
        for name in ('admin','user'):
            denied=p.request.post('/login/',data={'username':name,'password':''})
            assert not denied.ok or not denied.json().get('user')
        camera(p,pw,phase)
        settings=p.request.get('/config/1/get/').json()
        assert settings['name']=='Camera1'
        if phase=='install':
            assert p.request.post('/prefs/',data={'layout_columns':1,'fit_frames_vertically':True,'layout_rows':1,'resolution_factor':1,'framerate_factor':1}).ok
        assert p.request.get('/prefs/').json()['layout_columns']==1
        p.goto('/')
        p.wait_for_function('document.querySelector("img.camera")?.naturalWidth>300')
        if not p.locator('div.settings.open').count():p.locator('div.settings-button').first.click()
        p.locator('div.settings.open').wait_for()
        p.locator('#motionDetectionSectionDiv a.settings-section-title').wait_for()
    except Exception:
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code,div.modal-container')])
        import traceback
        print('Scenario lines:',[f.lineno for f in traceback.extract_tb(sys.exc_info()[2]) if f.filename.endswith('scenario.py')])
        raise RuntimeError('Camera verification failed') from None
