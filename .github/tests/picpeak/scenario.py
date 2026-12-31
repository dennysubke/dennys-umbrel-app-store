import sys,secrets
from pathlib import Path
from playwright.sync_api import expect


def verify(p,phase,fixture,version):
    key='Aa4!'+sys.stdin.readline().strip()
    ticket=sys.stdin.readline().strip()
    try:
        assert len(key)>35
        assert p.request.get('/api/admin/events',max_redirects=0).status in (401,403)
        if phase=='install':
            assert len(ticket)==32
            p.goto('/admin')
            field=p.locator('form input[type=text]:visible').first
            field.wait_for()
            field.fill(ticket)
            p.locator('form button[type=submit]:visible').first.click()
            p.locator('input[type=email]').fill('lina@example.org')
            for box in p.locator('input[type=password]').all(): box.fill(key)
            with p.expect_response('**/setup/admin') as admin:
                p.locator('form button[type=submit]:visible').first.click()
            assert admin.value.ok,admin.value.status
            p.locator('input[type=password]').first.wait_for(state='hidden')
            def post(path,data):
                return p.evaluate("""async ([path,data])=>(await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})).status""",[path,data])
            assert post('setup/complete',{}) in (200,201,204)
            def create(name,day,client):
                status=post('admin/events',dict(event_name=name,event_type='other',event_date=day,customer_name=client,customer_email='contact@example.org',admin_email='lina@example.org',require_password=True,password=secrets.token_urlsafe(24)+'9a!',expiration_days=90))
                assert status in (200,201),status
            create('Alpine Light','2026-12-29','Larch Studio')
        else:
            assert not ticket
            p.goto('/admin/login')
            p.locator('input[type=email]').fill('lina@example.org')
            p.locator('input[autocomplete=current-password]').fill(key)
            p.locator('form button[type=submit]:visible').first.click()
            p.locator('input[autocomplete=current-password]').wait_for(state='hidden')
        def event():
            response=p.request.get('/api/admin/events')
            assert response.ok
            return next(e for e in response.json()['events'] if e['event_name']=='Alpine Light')
        item=event()
        if phase=='install':
            upload=p.evaluate("""async id=>{
                let c=document.createElement('canvas');c.width=640;c.height=480;
                const ctx=c.getContext('2d');ctx.fillStyle='#267066';ctx.fillRect(0,0,640,480);
                ctx.fillStyle='#fed582';ctx.beginPath();ctx.arc(190,220,90,0,7);ctx.fill();
                const form=new FormData();form.append('photos',await new Promise(r=>c.toBlob(r,'image/png')),'alpine.png');
                const r=await fetch('/api/admin/photos/'+id+'/upload',{method:'POST',body:form});
                if(!r.ok)return null; const body=await r.json();return body.photos.length===1 && body.upload_id;
            }""",item['id'])
            assert upload
            p.wait_for_function("""async id=>{
                let r=await fetch('/api/admin/photos/uploads/'+id+'/status');
                if(!r.ok)return false;
                const summary=await r.json();return summary.complete===1 && summary.photos[0].original_filename==='alpine.png';
            }""",arg=upload,polling=1000,timeout=60000)
        assert int(event()['photo_count'])==1
        p.goto('/admin/events')
        expect(p.get_by_text('Alpine Light',exact=True).first).to_be_visible(timeout=20000)
        p.goto('/admin/events/new')
        expect(p.get_by_text('Gallery Details',exact=True).first).to_be_visible(timeout=15000)
    except Exception as exc:
        print(phase,type(exc).__name__,exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code')])
        raise AssertionError('Gallery check failed') from None
