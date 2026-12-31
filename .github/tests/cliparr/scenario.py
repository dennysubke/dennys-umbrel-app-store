import re
from pathlib import Path
from PIL import Image
from playwright.sync_api import expect

def verify(page,phase,fixture,version):
    try:
        state=page.request.get('/api/health').json()
        assert state['version'].lstrip('v')==version and state['status']==state['database']=='ok'
        page.get_by_role('button',name='Open Video',exact=True).click()
        dlg=page.get_by_role('dialog')
        dlg.locator('input[type=file]').set_input_files(fixture/'Ridge.webm')
        dlg.wait_for(state='hidden')
        export=page.get_by_role('button',name='Export',exact=True)
        expect(export).to_be_enabled()
        page.wait_for_function("document.querySelector('video')?.readyState >= 2 || document.querySelector('canvas')?.width>100")
        if phase=='restart':
            page.get_by_role('button',name='Crop video',exact=True).click()
            expect(page.locator('cropper-canvas').first).to_be_visible()
            return
        export.click()
        dlg.get_by_role('combobox',name='Output type').click()
        page.get_by_role('option',name='GIF',exact=True).click()
        with page.expect_download(timeout=180000) as event:
            dlg.get_by_role('button',name=re.compile('export gif',re.I)).click()
        path=fixture/'flight.gif'
        event.value.save_as(path)
        with Image.open(path) as gif:
            assert gif.format=='GIF' and gif.n_frames>10 and gif.width>100
            first=gif.convert('RGB').tobytes()
            gif.seek(gif.n_frames//2)
            assert gif.convert('RGB').tobytes()!=first
    except Exception:
        print(phase,'dialogs',page.get_by_role('dialog').count(),'canvases',page.locator('canvas').count())
        if '/app-auth' not in page.url:
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,pre,code')],timeout=4000)
        raise
