import os,time
from datetime import date
from pathlib import Path
from playwright.sync_api import expect

def verify(page,phase,fixture,version):
    api=page.request
    record=fixture/'entry-id'
    title='A drop in upstream power'
    secret=os.environ['MODEM_TEST']
    def fill(box):
        try:box.fill(secret)
        except Exception:raise RuntimeError('Credential field unavailable') from None
    try:
        if phase=='install':
            fill(page.get_by_label('New admin password'))
            fill(page.get_by_label('Repeat password'))
            page.get_by_role('button',name='Set password and continue').click()
            page.locator('#start-demo-btn').click()
        else:
            page.locator('#login-password').wait_for()
            assert api.get('/api/report',max_redirects=0).status==401
            fill(page.locator('#login-password'))
            page.locator('button.login-submit').click()
        expect(page.locator('.hero-card').first).to_be_visible(timeout=90000)
        assert any(c['name']=='denny_docsight_session' and c['secure'] and c['httpOnly'] for c in page.context.cookies())
        deadline=time.monotonic()+90
        while True:
            health=api.get('/health').json()
            assert health['version'].lstrip('v')==version
            if health['docsis_health']!='waiting':break
            if time.monotonic()>deadline:raise RuntimeError('No signal analysis')
            time.sleep(2)
        if phase=='install':
            status,entry=page.evaluate("""async body=>{
                let r=await fetch('/api/journal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
                return [r.status,r.ok?(await r.json()).id:null]
            }""",dict(date=date.today().isoformat(),title=title,description='Check the drop cable.'))
            assert status==201 and int(entry)>0
            record.write_text(str(entry))
        assert api.get('/api/journal/'+record.read_text()).json()['title']==title
        report=api.get('/api/report?days=7&lang=en',timeout=90000)
        assert report.ok and report.body().startswith(b'%PDF-') and len(report.body())>1024
    except Exception:
        print(phase,'hero:',page.locator('.hero-card').count(),'forms:',page.locator('form').count())
        if '/app-auth' not in page.url:
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,pre,code')],timeout=4000)
        raise
