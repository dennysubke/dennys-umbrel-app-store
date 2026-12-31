import json,time
from pathlib import Path
from playwright.sync_api import expect

def owl(items):
    return next((d for d in items if d['scientificName'].lower()=='strix aluco' and d['confidence']>=0.35),None)

def verify(page,phase,fixture,version):
    assert version=='20261122'
    skip=page.get_by_role('button',name='Skip',exact=True)
    status=None
    try:
        page.get_by_role('button',name='Dashboard',exact=True).first.wait_for(state='attached')
        until=time.monotonic()+175
        saved=fixture/'owl-id.json'
        while True:
            if skip.count()==1 and skip.is_visible():skip.click()
            r=page.request.get('/api/v2/detections/recent')
            status=r.status
            assert r.ok and 'application/json' in r.headers.get('content-type','')
            item=owl(r.json())
            if item:break
            if time.monotonic()>until:raise AssertionError('no owl classification')
            time.sleep(3)
        key=[int(item['id']),item['date'],item['time']]
        if phase=='install':saved.write_text(json.dumps(key))
        else:assert key==json.loads(saved.read_text())
        page.goto('/ui/detections/'+str(key[0]),wait_until='domcontentloaded')
        expect(page.get_by_text('Strix aluco',exact=False).filter(visible=True).first).to_be_visible()
        if skip.count()==1 and skip.is_visible():skip.click()
        expect(page.get_by_text('Tawny Owl',exact=True).filter(visible=True).first).to_be_visible()
        expect(page.get_by_text('Detection Details',exact=True).filter(visible=True).first).to_be_visible()
    except Exception:
        print(phase,'API status:',status,'wizard:',skip.count())
        if page.locator('body').count() and '/app-auth' not in page.url:
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,pre,code')],timeout=4000)
        raise
