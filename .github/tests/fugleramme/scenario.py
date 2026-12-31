from pathlib import Path
from playwright.sync_api import expect

import time

def require_species(fetch,delay,attempts=18):
    for i in range(attempts):
        if 'data-species="Parus major"' in fetch():
            return i
        if i+1<attempts:delay(min(i+1,5))
    raise AssertionError('No great tit in detector-backed admin page')

def verify(page,phase,fixture,version):
    try:
        page.emulate_media(reduced_motion='reduce')
        if phase=='restart':
            # The first render can cache a failed detector probe before the fixture starts.
            # The admin page does not refresh its initial species list on its own.
            def snapshot():
                result=page.request.get('/admin',headers={'Cache-Control':'no-cache'})
                assert result.ok
                return result.text()
            print('Detector readiness retries:',require_species(snapshot,time.sleep))
        page.goto('/admin')
        expect(page.locator('footer')).to_contain_text('v'+version)
        page.locator('#detector-tab').click()
        url=page.locator('[name=detector_url]')
        if phase=='install':
            url.fill('http://127.0.0.1:18090')
            with page.expect_navigation(wait_until='domcontentloaded',timeout=60000):
                page.locator('#save').click()
            page.locator('#detector-tab').click()
        expect(url).to_have_value('http://127.0.0.1:18090')
        page.locator('#display-tab').click()
        page.wait_for_function('Number(document.querySelector("#count").textContent)>0 && document.querySelector("#shot").naturalWidth>100',timeout=65000)
        expect(page.locator('#species [data-species="Parus major"]')).to_have_count(1,timeout=45000)
        page.goto('/')
        frame=page.locator('#collage')
        frame.wait_for(state='visible',timeout=60000)
        # The kiosk replaces the initial src on its first state tick. Decode a stable snapshot.
        page.wait_for_function('()=>{const e=document.querySelector("#collage");return e.complete && e.currentSrc.includes("collage.png?v=") && e.naturalWidth>500 && e.naturalHeight>300}',timeout=60000)
        assert frame.evaluate('async e=>{const snap=new Image();snap.src=e.currentSrc;await snap.decode();return snap.naturalWidth>500 && snap.naturalHeight>300}')
        assert frame.evaluate('e=>e.naturalWidth>500 && e.naturalHeight>300')
        data=page.request.get('/collage.png')
        assert data.ok and data.body().startswith(b'\x89PNG') and len(data.body())>50000
        print(phase,'detector settings, species preview and decoded illustration verified')
    except Exception:
        Path('diagnostics').mkdir(exist_ok=True)
        print(phase,'preview count:',page.locator('#shot').count())
        page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,#tab-detector,#tab-security')])
        raise
