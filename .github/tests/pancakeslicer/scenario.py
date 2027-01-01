import math
import struct


def vase():
    # Fluted sample vase, no printer connection or hardware commands.
    rings=[]
    for i in range(25):
        pts=[]
        for k in range(96):
            t=math.pi*k/48
            r=29+9*math.sin(i/4)+3*math.cos(12*t+i*.34)
            pts.append((r*math.cos(t),r*math.sin(t),i*4))
        rings.append(pts)
    faces=[]
    for k in range(96):
        j=(k+1)%96
        faces.extend([((0,0,0),rings[0][j],rings[0][k]),((0,0,96),rings[-1][k],rings[-1][j])])
        for a,b in zip(rings,rings[1:]):
            faces.extend([(a[k],a[j],b[j]),(a[k],b[j],b[k])])
    return bytes(80)+struct.pack('<I',len(faces))+b''.join(struct.pack('<12fH',0,0,0,*a,*b,*c,0) for a,b,c in faces)

from browser import launch, sync_playwright
from playwright.sync_api import expect
import re


def explore(page):
    origin='http://127.0.0.1:6953/'
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin) else r.abort())
    page.goto(origin)
    def click(label):
        page.get_by_role('button',name=label,exact=True).click()
    def shot(name):
        page.mouse.move(1,1)
        page.evaluate('document.fonts.ready')
        page.evaluate('new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))')
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    page.locator('.app-menu-button:visible').click()
    page.get_by_text('Setup',exact=True).click()
    page.locator('.setup-model').first.wait_for()
    shot('printers')
    page.locator('.setup-model').first.click()
    click('Next')
    click('Next')
    click('Skip')
    click('Next')
    click('Start printing')
    with page.expect_file_chooser() as picker:
        page.keyboard.press('Control+i')
    picker.value.set_files({'name':'Fluted vase.stl','mimeType':'model/stl','buffer':vase()})
    action=page.get_by_role('button',name='Slice plate',exact=True)
    expect(action).to_be_enabled()
    shot('prepare')
    with page.expect_response(lambda r:r.url.endswith('/api/jobs') and r.request.method=='POST',timeout=90000) as job:
        action.click()
    assert job.value.ok
    expect(page.get_by_role('button',name=re.compile('^Export (G-code|sliced file)$')).first).to_be_enabled(timeout=180000)
    click('Preview')
    expect(page.get_by_role('button',name='Preview',exact=True)).to_have_attribute('aria-pressed','true')
    shot('preview')

with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(locale='en-US',viewport={'width':1500,'height':720},device_scale_factor=2)
    page.set_default_timeout(30000)
    expect.set_options(timeout=30000)
    try:
        explore(page)
    except Exception:
        page.screenshot(path='screens/diagnosis.png')
        raise
    finally:
        browser.close()
