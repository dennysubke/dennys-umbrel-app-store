import json,re,secrets,subprocess
from playwright.sync_api import expect

def signer(page,origin,secret):
    def respond(source,event=None):
        if source['frame']!=page.main_frame or not page.url.startswith(origin+'/'):raise ValueError('Origin')
        if event is not None:
            lines=event['content'].splitlines()
            if event['kind']!=27235 or event['tags'] or len(lines)!=6 or lines[2]!='Origin: '+origin or lines[4]!='Purpose: login':raise ValueError('Login only')
        js="""import {getPublicKey,finalizeEvent} from 'nostr-tools/pure';import fs from 'node:fs';
        let [hex,event]=JSON.parse(fs.readFileSync(0,'utf8'));let key=Buffer.from(hex,'hex');
        console.log(JSON.stringify(event?finalizeEvent(event,key):getPublicKey(key)))"""
        p=subprocess.run(['docker','exec','-i','web','node','--input-type=module','-e',js],capture_output=True,text=True,input=json.dumps([secret,event]),timeout=15)
        if p.returncode:raise ValueError('Ephemeral signer failed')
        return json.loads(p.stdout)
    page.expose_binding('fixtureSign',respond)
    page.add_init_script("if(location.origin==="+json.dumps(origin)+"){window.nostr={getPublicKey:()=>window.fixtureSign(null),signEvent:e=>window.fixtureSign(e)}}")

def login(page,origin,secret):
    signer(page,origin,secret)
    page.goto(origin+'/login',wait_until='domcontentloaded')
    ext=page.get_by_role('button',name=re.compile('Browser Extension',re.I))
    expect(ext).to_be_enabled(timeout=18000)
    with page.expect_response(lambda r:r.url==origin+'/auth/nostr/verify' and r.request.method=='POST',timeout=30000) as verification:
        ext.click()
    assert verification.value.ok,verification.value.status
    page.wait_for_url(origin+'/dashboard**',timeout=30000)

from browser import launch,sync_playwright
import socket,threading,socketserver,select
class Bridge(socketserver.BaseRequestHandler):
    def handle(self):
        with socket.create_connection(('172.26.31.10',3000)) as upstream:
            a=self.request
            while True:
                ready=select.select([a,upstream],[],[],45)[0]
                if not ready:return
                for src in ready:
                    data=src.recv(65536)
                    if not data:return
                    (a if src is upstream else upstream).sendall(data)

origin='http://localhost:6962'
with socketserver.ThreadingTCPServer(('127.0.0.1',6962),Bridge) as server,sync_playwright() as pw:
    server.daemon_threads=True
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1500,'height':930},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    page.route_web_socket('**/*',lambda ws:ws.close())
    page.on('response',lambda r:print('Local auth',r.status) if '/auth/nostr/' in r.url else None)
    try:
        login(page,origin,secrets.token_hex(32))
    except Exception as exc:
        print('Login check:',type(exc).__name__,'buttons',page.get_by_role('button').count())
        raise SystemExit(1) from None
    print('Signed login confirmed')
    sql = """UPDATE "User" SET "nostrProfile" = jsonb_build_object('name','Needle Room') WHERE (SELECT COUNT(*) FROM "User")=1;"""
    result=subprocess.run(['docker','exec','-i','postgres','psql','-X','-v','ON_ERROR_STOP=1','-U','smartflow','-d','smartflow'],input=sql,text=True,capture_output=True,check=True)
    assert 'UPDATE 1' in result.stdout
    for route in ['templates/new/post','compose?type=thread','compose?type=article']:
        key=route.split('=')[-1].replace('/','-')
        res=page.goto('/dashboard/'+route,wait_until='domcontentloaded')
        print(key,res.status)
        if not res.ok:continue
        try:
            page.locator('main:visible').first.wait_for(timeout=5000)
            if key=='drafts':page.get_by_text('Vinyl night',exact=False).first.wait_for(timeout=6000)
        except Exception:print('Check UI',key)
        expect(page.get_by_text('Extension ready',exact=True).first).to_be_visible(timeout=15000)
        fields={
            'poll':[('What do you want to ask?', 'Which record opens our Friday set?'),('Option 1','Midnight Brass'),('Option 2','The Velvet Signal')],
            'templates-new-post':[('Share an update','Fresh from the listening booth: our record of the week is…'),('Weekly tip','Record of the week')],
            'thread':[('Write this part of the thread','Three things we learnt pressing our first single. First up: listen to the test pressing on more than one turntable.')],
            'article':[('Write a title','Inside the listening booth'),('Short line','A field guide to the records on our studio shelves.')],
        }
        try:
            if key=='article':page.get_by_text('Preparing your writing',exact=False).wait_for(state='hidden',timeout=12000)
            if key=='calendar':page.locator('main').get_by_text('Today',exact=False).first.wait_for(timeout=5000)
            for label,value in fields.get(key,[]):
                field=page.get_by_placeholder(label,exact=False).first
                field.fill(value,timeout=5000);expect(field).to_have_value(value)
            page.locator('main h1,main h2').first.hover(timeout=2500)
        except Exception as e: print('Inspect fields',key,type(e).__name__)
        page.evaluate('document.fonts.ready')
        if not all(page.get_by_placeholder(label,exact=False).first.count() and page.get_by_placeholder(label,exact=False).first.input_value()==value for label,value in fields[key]): continue
        if key=='thread':
            expect(page.get_by_text('Your post preview will appear here.',exact=True)).to_have_count(0,timeout=9000)
        if key=='article':
            ed=page.locator('.ProseMirror[contenteditable=true]').first
            ed.click(timeout=10000)
            page.keyboard.insert_text('We start every Friday with a blind listen. Today the first clue was a muted trumpet, followed by a bass line nobody could sit still for.')
            expect(ed).to_contain_text('muted trumpet')
        page.locator('main').first.click(position={'x':4,'y':5})
        sensitive=re.search(r'(nsec1)|(npub1)|([a-f0-9]{64})',page.locator('body').inner_text())
        if page.locator('input[type=password]:visible').count() or sensitive:
            print('Excluded private view',key,sensitive.lastindex if sensitive else 0)
            continue
        page.screenshot(path='screens/'+key+'.png',animations='disabled')
    browser.close();server.shutdown()
