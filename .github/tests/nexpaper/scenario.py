import sys
import time
from pathlib import Path
from playwright.sync_api import expect


def verify(p, phase, fixture, version):
    step = 'account form'
    try:
        password = sys.stdin.readline().strip() + 'Q7!'
        code = sys.stdin.readline().strip()
        assert len(password) >= 36 and len(code) >= 16
        fresh = phase == 'install'
        expect(p.locator('form input[type=password]').first).to_be_visible()
        api = p.request
        base = '/api/v1'
        headers = {'X-Nexpaper-Client': 'tab-e2esetup0', 'Origin': p.evaluate('location.origin')}
        state = api.get(base + '/setup', headers=headers).json()
        assert state['needs_setup'] == fresh and not state['signed_in']
        step = 'operator sign in'
        data = dict(name='avery', password=password)
        if fresh:
            assert state['code_required']
            data.update(display_name='Avery', password_confirm=password, language='en', code=code, update_check=False)
        else:
            data.update(remember=False)
        signed = api.post(base + ('/setup' if fresh else '/auth/login'), headers=headers, data=data)
        assert signed.ok and api.get(base + '/auth/me', headers=headers).ok
        step = 'archive intake'
        files = base + '/documents'
        original = fixture / 'paper.png'
        marker = fixture / 'paper-id'
        if fresh:
            canvas = p.evaluate("""() => {
                const c=document.createElement('canvas');c.width=1100;c.height=720;
                const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height);
                ctx.fillStyle='black';ctx.font='52px sans-serif';ctx.fillText('Harbor receipt 5287',80,145);
                return c.toDataURL().split(',')[1];
            }""")
            import base64
            original.write_bytes(base64.b64decode(canvas, validate=True))
            reply = api.post(files, headers=headers, multipart={'file':dict(name='Harbor.png', mimeType='image/png', buffer=original.read_bytes())})
            assert reply.status == 201
            item = reply.json()['items'][0]
            assert item['status'] == 'accepted'
            marker.write_text(str(item['document']['id']))
        step = 'document and original'
        doc = files + '/' + marker.read_text()
        record = api.get(doc, headers=headers)
        assert record.ok and record.json()['id'] == int(marker.read_text())
        first = doc + '/versions/1'
        download = api.get(first + '/file', headers=headers)
        assert download.ok and download.body() == original.read_bytes()
        step = 'rendered preview'
        deadline = time.monotonic() + 90
        while True:
            preview = api.get(first + '/preview', headers=headers)
            if preview.ok and preview.body()[8:12] == b'WEBP':
                break
            assert time.monotonic() < deadline
            time.sleep(1)
        print(phase, 'verified operator, original PNG and WebP preview')
    except Exception as exc:
        print(phase, step, type(exc).__name__, 'failed at', exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png', mask=[p.locator('input,textarea,pre,code,canvas,svg,img,[role=alert]')])
        raise AssertionError('nexpaper check failed') from None
