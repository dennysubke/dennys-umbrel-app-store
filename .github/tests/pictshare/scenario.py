from PIL import Image,ImageDraw
from io import BytesIO
from playwright.sync_api import expect

def poster(i):
    im=Image.new('RGB',(800,800),['#ffd462','#e9555a','#155573','#91d3cd','#512f65','#e6ac98'][i]);d=ImageDraw.Draw(im)
    if i==0:
        d.ellipse((135,122,673,660),'#ed6545');d.polygon([(364,176),(198,240),(60,186),(206,93)],'#215446');d.line((380,150,428,70),'#3e2132',22)
    elif i==1:
        d.rectangle((224,445,582,709),'#ffd990');d.ellipse((209,170,594,512),'#eaa4be');d.ellipse((352,94,443,187),'#88182e');d.arc((376,35,542,180),180,276,'#182742',15)
    elif i==2:
        d.polygon([(82,390),(546,84),(546,653)],'#f69439');d.rectangle((540,60,650,686),'#f1dab9');d.ellipse((184,318,370,451),'#df5344')
    elif i==3:
        d.rounded_rectangle((241,109,567,590),118,'#f15658');d.rectangle((248,277,560,418),'#fff3da');d.rounded_rectangle((365,559,431,731),30,'#de9350')
    elif i==4:
        d.chord((68,77,732,732),0,180,'#49b387');d.chord((102,111,698,698),0,180,'#ff746d');d.ellipse((370,487,408,545),'#291936')
    else:
        d.ellipse((117,110,683,675),'#fff0b0');d.ellipse((205,280,463,538),'#ffa331')
    buf=BytesIO();im.save(buf,'PNG');return dict(name=['Orange','Cupcake','Pizza','Ice pop','Melon','Egg'][i]+'.png',mimeType='image/png',buffer=buf.getvalue())

import json,re,sys
from pathlib import Path

def verify(p,phase,fixture,version):
    record=fixture/'media.json'
    origin=p.evaluate('location.origin')
    try:
        p.locator('#dropzone').wait_for()
        assert version in p.locator('body').inner_text()
        if phase=='install':
            images=[]
            for i in range(2):
                with p.expect_response(lambda r:r.url.endswith('/api/upload') and r.request.method=='POST') as event:
                    p.locator('input.dz-hidden-input').last.set_input_files(poster(i))
                result=event.value.json()
                assert result['status']=='ok' and result['url']==origin+'/'+result['hash']
                images.append(result['hash'])
            p.goto('/')
            p.locator('#my-uploads-tab').click()
            expect(p.locator('.uploads-select')).to_have_count(2)
            for box in p.locator('.uploads-select').all(): box.check()
            with p.expect_response(lambda r:r.url.endswith('/api/album')) as event:
                p.locator('#my-uploads-make-album').click()
            album=event.value.json()['hash']
            p.locator('#paste-tab').click()
            p.locator('#pasteType').select_option('md')
            p.locator('#pasteText').fill('# Picnic club\n\nBring extra napkins')
            with p.expect_response(lambda r:r.url.endswith('/api/upload') and r.request.method=='POST') as event:
                p.locator('#submitPaste').click()
            note=event.value.json()['hash']
            assert all(re.fullmatch(r'[a-z0-9]+[.]png',item) for item in images)
            assert re.fullmatch(r'[a-z0-9]+[.]album',album)
            # The paste handler detects text/plain independently of the editor mode.
            assert re.fullmatch(r'[a-z0-9]+[.](?:txt|md)',note)
            record.write_text(json.dumps([images,album,note]))
        images,album,note=json.loads(record.read_text())
        p.goto('/'+album)
        expect(p.locator('.album-item img')).to_have_count(2)
        p.wait_for_function('Array.from(document.querySelectorAll(".album-item img")).every(i=>i.naturalWidth===200 && i.naturalHeight===200)')
        for i,item in enumerate(images):
            r=p.request.get('/'+item,headers={'Accept':'image/png'})
            assert r.ok and Image.open(BytesIO(r.body())).convert('RGB').tobytes()==Image.open(BytesIO(poster(i)['buffer'])).tobytes()
        r=p.request.get('/raw/'+note)
        expected=b'# Picnic club\n\nBring extra napkins'
        # The front controller adds PHP_EOL after the raw handler echoes the file.
        assert r.ok and r.body()==expected+b'\n'
        download=p.request.get('/download/'+note)
        assert download.ok and download.body()==expected
    except Exception:
        Path('diagnostics').mkdir(exist_ok=True)
        p.goto('/')
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code,#uploadinfo,#my-uploads-pane')])
        import traceback
        print('Scenario lines:',[f.lineno for f in traceback.extract_tb(sys.exc_info()[2]) if f.filename.endswith('scenario.py')])
        raise RuntimeError('Media verification failed') from None
