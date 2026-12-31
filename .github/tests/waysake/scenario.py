import sys,struct,zlib
from pathlib import Path
from playwright.sync_api import expect


def picture(i):
    def chunk(tag,body):
        return struct.pack('>I',len(body))+tag+body+struct.pack('>I',zlib.crc32(tag+body))
    rows=b''.join(b'\0'+bytes((40+i*18,y%256,137))*640 for y in range(480))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',640,480,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')


def verify(p,phase,fixture,version):
    key=sys.stdin.readline().strip()
    origin=p.evaluate('location.origin')
    p.context.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
    api=p.request
    try:
        health=api.get('/api/health').json()
        assert key and health['ok'] and health['auth'] and health['version']['commit']=='9b5b773'
        assert api.get('/api/media').status==401
        p.locator('input[type=password]').fill(key)
        p.locator('button[type=submit]').click()
        with p.expect_response(lambda r:r.url.endswith('/api/me') and r.request.method=='POST') as me:
            p.locator('.picker__person').filter(has_text='Alex').click()
        assert me.value.ok
        p.locator('nav.tabs').first.wait_for(state='attached')
        if phase=='install':
            batch=api.post('/api/imports').json()['id']
            for i in range(8):
                x,y=[(52.37,4.90),(38.72,-9.14)][i//4]
                res=api.post('/api/media?import='+str(batch),multipart={'lat':str(x),'lon':str(y),'takenAtLocal':f'2025-{i//4+1:02d}-{1+i%4:02d}T11:15:00','file':{'name':f'print-{i}.png','mimeType':'image/png','buffer':picture(i)}})
                assert res.status==201 and not res.json()['duplicate']
            assert api.post(f'/api/imports/{batch}/confirm').ok
        p.goto('/photos')
        p.wait_for_function("""async ()=>{const r=await fetch('/api/media'); if(!r.ok)return false;
            const a=(await r.json()).items;return a.length===8 && a.every(i=>i.hasThumbs && i.takenAtLocal);}""",polling=800,timeout=60000)
        media=sorted(api.get('/api/media').json()['items'],key=lambda x:x['takenAtLocal'])
        for i,row in enumerate(media):
            assert row['lat'] in (52.37,38.72)
            assert api.get('/api/media/'+str(row['id'])+'/original').body()==picture(i)
            assert api.get('/api/media/'+str(row['id'])+'/thumb').ok
        assert len(api.get('/api/trips').json())==2
        p.goto('/pays')
        for country in ('Portugal','Netherlands'):
            expect(p.get_by_text(country,exact=True).first).to_be_visible()
        assert api.post('/api/logout').ok and api.get('/api/media').status==401
    except Exception as exc:
        print(phase,type(exc).__name__,exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code')])
        raise AssertionError('Travel library check failed') from None
