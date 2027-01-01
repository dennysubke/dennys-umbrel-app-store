from playwright.sync_api import expect
import re,secrets

def onboard(page,pwd):
    page.get_by_text('Which database should KeptBox use?').wait_for()
    page.get_by_role('button',name='Continue',exact=True).click()
    page.get_by_label('Username').fill('robin')
    page.get_by_label('Email').fill('robin@example.invalid')
    page.get_by_label('Password',exact=True).fill(pwd)
    page.get_by_role('checkbox',name=re.compile('Tell me when a new version')).uncheck()
    page.get_by_role('button',name='Create account').click()
    page.get_by_role('heading',name='Find the people in your photos?').wait_for()
    page.get_by_role('button',name='Continue',exact=True).click()
    page.get_by_role('heading',name='Files from elsewhere?').wait_for()
    page.get_by_role('button',name='Later',exact=True).click()
    page.get_by_text('Drop files here to get started').wait_for()

def upload(page,files):
    page.locator('input[type=file][multiple]:not([accept])').set_input_files(files)
    panel=page.get_by_role('region',name='Uploads')
    expect(panel).to_contain_text(re.compile('complete'),timeout=30000)
    panel.get_by_role('button',name='Close').click()
    page.get_by_text('Coast notes.txt',exact=True).first.wait_for()
import io,random
from PIL import Image,ImageDraw

def samples():
    files=[dict(name='Coast notes.txt',mimeType='text/plain',buffer=b'North coast, low tide at noon.')]
    for k,(name,sky,water) in enumerate([('Headland','#eab558','#793f53'),('Tidepool','#abd6cf','#186080'),('Sunrise','#e99079','#354280'),('Fjord','#b2b4de','#302949'),('Marsh','#c8d993','#226e72'),('Cove','#f7be99','#9d3646')]):
        rand=random.Random(k)
        im=Image.new('RGB',(800,530),sky);draw=ImageDraw.Draw(im)
        x=rand.randint(130,660);y=rand.randint(80,240);draw.ellipse((x-60,y-60,x+60,y+60),fill='#fff5ce')
        for z in range(3):
            draw.polygon([(0,530)]+[(u,rand.randrange(150+z*85,330+z*55)) for u in range(0,801,80)]+[(800,530)],fill=water if z==2 else ['#c37868','#484267'][z])
        for l in range(60):
            x=rand.randrange(800);y=rand.randrange(428,530);draw.line((x,y,x+rand.randint(4,70),y),fill=sky,width=2)
        out=io.BytesIO();im.save(out,format='PNG');files.append(dict(name=name+'.png',mimeType='image/png',buffer=out.getvalue()))
    return files
from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    page.goto('/')
    onboard(page,secrets.token_urlsafe(27))
    upload(page,samples())
    def shot(name):
        page.evaluate('document.fonts.ready')
        assert not page.locator('input[type=password]:visible,[role=dialog]:visible').count()
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    shot('files')
    page.get_by_role('list',name='Files by type').get_by_role('link',name='Photos').click()
    page.get_by_role('button',name='Headland.png',exact=True).wait_for()
    page.wait_for_function("Array.from(document.querySelectorAll('[role=button] img')).filter(x=>x.complete&&x.naturalWidth>0).length>=6",timeout=30000)
    shot('photos')
    page.get_by_role('link',name='Storage report').click()
    page.get_by_role('region',name='By type').get_by_role('link',name=re.compile('Photos')).wait_for()
    shot('report')
    page.get_by_role('link',name='Recent',exact=True).click()
    page.get_by_role('heading',name='Today',exact=True).wait_for()
    shot('recent')
    browser.close()
