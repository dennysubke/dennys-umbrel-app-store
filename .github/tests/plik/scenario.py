from pathlib import Path
from urllib.parse import urljoin,urlsplit
import re,traceback,base64
from playwright.sync_api import expect


def verify(p,phase,fixture,version):
    out=Path('diagnostics');out.mkdir(exist_ok=True)
    name='harbor.txt'
    data=b'West Pier - ferry at 09:00.\n'
    saved=fixture/'transfer-id'
    try:
        p.get_by_text('Drop, paste or click to select files').wait_for()
        assert p.request.get('/version').json()['version'].lstrip('v')==version
        assert p.request.get('/config').json()['maxFilePerUpload']==50
        if phase=='install':
            word=p.locator('.plik-logo-text:visible').first
            expect(word).to_have_text('Plik')
            p.evaluate('document.fonts.ready')
            box=word.bounding_box()
            box.update(x=box['x']-8,width=box['width']+16)
            snap=p.context.new_cdp_session(p).send('Page.captureScreenshot',{'format':'png','clip':dict(box,scale=12)})
            (out/'wordmark.png').write_bytes(base64.b64decode(snap['data']))
            p.locator('input[type=file]').set_input_files({'name':name,'mimeType':'text/plain','buffer':data})
            expect(p.get_by_text(name,exact=True).first).to_be_visible()
            with p.expect_response(lambda r:r.url.endswith('/upload') and r.request.method=='POST') as event:
                p.get_by_role('button',name='Upload',exact=True).click()
            expect(p.get_by_role('link',name=name).first).to_be_visible()
            identifier=event.value.json()['id']
            assert re.fullmatch('[A-Za-z0-9_-]+',identifier)
            saved.write_text(identifier)
        else:
            p.goto('/#/?id='+saved.read_text())
        link=p.get_by_role('link',name=name).first
        expect(link).to_be_visible()
        href=urljoin(p.url,link.get_attribute('href'))
        assert urlsplit(href).netloc==urlsplit(p.url).netloc and href.startswith('https://')
        assert '/file/'+saved.read_text()+'/' in href
        response=p.request.get(href+'?dl=1',max_redirects=0)
        assert response.status==200 and response.body()==data
        print(phase,'transfer and original file verified')
    except Exception as exc:
        print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
        p.screenshot(path=out/'panes.png',mask=[p.locator('input,textarea,code,pre,.sidebar-section,a,canvas,[role=alert],.wrap-anywhere')])
        raise AssertionError('Transfer check failed') from None
