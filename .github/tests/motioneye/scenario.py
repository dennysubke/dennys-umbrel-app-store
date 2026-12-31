import sys,time
from io import BytesIO
from PIL import Image

def camera(p,pw,phase):
    api=p.request
    result=api.post('/login/',data={'username':'admin','password':pw})
    assert result.ok and result.json().get('user')=='admin'
    if phase=='install':
        response=api.post('/config/add/',data={'proto':'netcam','scheme':'mjpeg','host':'127.0.0.1','port':'17982','path':'/stream','username':'','password':''})
        assert response.ok and not response.json().get('error')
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

def capture(p,mode,shot):
    camera(p,sys.stdin.readline().strip(),'install')
    p.goto('/')
    p.wait_for_function('document.querySelector("img.camera")?.naturalWidth>300')
    shot('live')
    if not p.locator('div.settings.open').count():p.locator('div.settings-button').first.click()
    p.locator('div.settings.open').wait_for()
    for ident,name in [('deviceSectionDiv','device'),('motionDetectionSectionDiv','movement'),('stillImagesSectionDiv','still')]:
        section=p.locator('#'+ident)
        if not section.is_visible():continue
        table=section.locator('xpath=following-sibling::table[1]')
        if not table.is_visible():section.locator('a.settings-section-title').click()
        table.wait_for(timeout=5000)
        section.evaluate('s=>s.scrollIntoView({block:"start"})')
        p.wait_for_function('!window.jQuery(":animated").length')
        shot(name)
        section.locator('a.settings-section-title').click()
