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
        p=subprocess.run(['docker','exec','-i','smartflowsocial-host','docker','exec','-i','denny-smartflowsocial_web_1','node','--input-type=module','-e',js],capture_output=True,text=True,input=json.dumps([secret,event]),timeout=15)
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

def verify(page,phase,fixture,version):
    import sys
    origin=page.evaluate('location.origin')
    assert version=='1.1.0' and origin.startswith('https://') and origin.endswith('.local:6962')
    page.route_web_socket('**/*',lambda ws:ws.close())
    secret=sys.stdin.readline().strip()
    assert re.fullmatch('[0-9a-f]{64}',secret)
    login(page,origin,secret)
    print('Signed login confirmed')
    title='Vinyl night starts at seven'
    if phase=='install':
        res=page.request.post(origin+'/dashboard/compose',headers={'Origin':origin},form={'_action':'save-draft','content':title},max_redirects=0)
        assert res.status==200 and b'draftSaved' in res.body()
        print('Draft accepted')
    page.goto(origin+'/dashboard/drafts',wait_until='domcontentloaded')
    expect(page.get_by_text(title,exact=True).first).to_be_visible(timeout=30000)
    print('Draft verified',phase)
