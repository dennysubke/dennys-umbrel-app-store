import secrets,io,base64,re
from PIL import Image,ImageDraw
from playwright.sync_api import expect

def poster(n):
    pairs=[('173258','f6b249'),('dd6745','ffe1ad'),('1f6b61','ffe5a0'),('9d374a','f7a395'),('efb458','424763'),('23516b','ace4cb'),('522457','ffa260'),('386078','f7c478'),('1d4643','bedc94'),('db8955','672041')]
    bg,fg=['#'+v for v in pairs[n]]
    im=Image.new('RGB',(480,480),bg);d=ImageDraw.Draw(im)
    if n==0:
        d.ellipse((140,70,340,270),fg);d.polygon([(0,338),(150,168),(240,263),(300,230),(480,350),(480,480),(0,480)],'#f47952')
    elif n==1:
        d.ellipse((100,100,380,380),'#271f30');d.ellipse((195,195,285,285),fg);d.ellipse((233,233,247,247),bg)
    elif n==2:
        d.rounded_rectangle((70,150,410,364),25,fg);d.rectangle((152,112,290,161),fg);d.ellipse((137,159,330,352),bg);d.ellipse((160,180,302,322),'#193943')
    elif n==3:
        d.rectangle((95,110,310,386),fg);d.rectangle((135,78,361,355),'#fee6c2');d.rectangle((158,98,340,337),bg);d.polygon([(191,240),(247,140),(309,239),(249,298)],fg)
    elif n==4:
        d.ellipse((96,88,382,383),fg);d.ellipse((114,105,365,364),bg);d.ellipse((205,133,273,201),fg);d.polygon([(240,194),(167,300),(305,300)],fg)
    else:
        d.ellipse((65+22*(n-5),80,324,315),fg);d.polygon([(40,385),(95+n*19,150),(445,385)],'#f2e7cb');d.polygon([(10,410),(95+n*19,245),(265,410)],'#30354a')
    b=io.BytesIO();im.save(b,format='PNG');return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()

def upload(n):
    return dict(name='print.png',mimeType='image/png',buffer=base64.b64decode(poster(n).split(',')[1],validate=True))

def capture(p,mode,shot):
    p.set_default_timeout(12000)
    secret=secrets.token_urlsafe(24)+'4k!'
    p.locator('[name="user[username]"]').wait_for()
    shot('setup')
    for key,value in [('username','Rowan'),('email','rowan@example.org'),('plainPassword][first',secret),('plainPassword][second',secret)]:
        p.locator('[name="user['+key+']"]').fill(value)
    p.locator('[name="user[timezone]"]').select_option(value='Europe/Berlin',force=True)
    p.locator('form:has(input[type=password]) button[type=submit]').click()
    p.wait_for_url('**/collections')
    shot('empty')
    def add(kind,key,title,url,n):
        p.goto(url)
        field=p.locator('[name="'+kind+'['+key+']"]')
        field.fill(title)
        if kind=='item':
            p.locator('input[type=file][name="item[file]"]').set_input_files(upload(n))
            p.locator('[name="item[quantity]"]').fill('1')
        else:
            p.locator('[name="'+kind+'[file]"]').evaluate('(el,data)=>{el.value=data}',poster(n))
        p.locator('form:has([name="'+kind+'['+key+']"]) button[type=submit]:not([name=save_and_add_another]):visible').first.click()
        p.wait_for_url(re.compile('/collections/[^/?]+$'))
    for n,title in enumerate(['Travel prints','Vinyl records','Film cameras','Playing cards','Medallions']):
        add('collection','title',title,'/collections/add',n)
        if n==0: target=p.url
    snap_home=p.goto("/collections")
    shot("catalog")
    for n,name in enumerate(['North shore','Amber dawn','Blue fjord','Birch valley','Red ridge']):
        add('item','name',name,'/items/add?collection='+target.split('/')[-1],n+5)
    def snap(url,name):
        p.goto(url)
        p.evaluate('Promise.all(Array.from(document.images).filter(i=>i.getBoundingClientRect().top<innerHeight).map(i=>i.decode().catch(()=>{})))')
        shot(name)
    snap('/collections','home');snap(target,'prints')
    p.locator('[data-title="North shore"] a').first.click()
    p.wait_for_url('**/items/*');shot('detail')
    snap('/statistics','stats')
