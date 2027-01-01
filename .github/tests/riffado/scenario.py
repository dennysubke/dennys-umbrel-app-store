from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    password=secrets.token_hex(18)+'!qZ3'
    create=True
    try:
        import io,random,wave
        def audio(n):
            data=io.BytesIO()
            rng=random.Random(n)
            with wave.open(data,'wb') as wav:
                wav.setparams((1,1,8000,0,'NONE','NONE'))
                for k in range(160+n*35):
                    level=rng.randrange(1,28)
                    wav.writeframes(bytes(128+rng.randint(-level,level) for _ in range(800)))
            return data.getvalue()
        print('account')
        page.goto('/register' if create else '/login')
        if create:
            page.fill('#name','Robin Lane')
            page.fill('#confirmPassword',password)
        page.fill('#email','robin@example.org')
        page.fill('#password',password)
        page.locator('form button[type=submit]').first.click()
        page.wait_for_url('**/dashboard**')
        api=page.context.request
        if create:
            print('onboarding')
            for action in ['Next','Skip','Skip','Get Started']:
                page.get_by_role('button',name=action,exact=True).click()
            page.get_by_role('dialog').first.wait_for(state='hidden')
            print('upload')
            for n,title in enumerate(['Trail conditions','Camp kitchen checklist','North ridge briefing']):
                upload=api.post('/api/recordings/upload',multipart={'file':{'name':title+'.wav','mimeType':'audio/wav','buffer':audio(n)}},headers={'Origin':origin})
                assert upload.ok,upload.status
        rows=api.get('/api/recordings').json()['recordings']
        record=next(x for x in rows if x['filename']=='North ridge briefing')
        assert api.get('/api/recordings/'+record['id']+'/audio',max_redirects=0).body()==audio(2)
        page.goto('/dashboard')
        page.get_by_text('North ridge briefing',exact=False).first.wait_for()
        def snap(name):
            page.evaluate('document.fonts.ready')
            page.screenshot(path='screens/'+name+'.png',animations='disabled')
        snap('library')
        page.goto('/recordings/'+record['id'])
        page.get_by_text('North ridge briefing',exact=False).first.wait_for()
        page.wait_for_load_state('networkidle',timeout=12000)
        snap('record')
        page.goto('/settings')
        page.get_by_role('dialog').first.wait_for()
        page.wait_for_load_state('networkidle',timeout=12000)
        snap('settings')
        browser.close()
    except Exception as exc:
        print(type(exc).__name__,exc.__traceback__.tb_lineno,page.evaluate("Array.from(document.querySelectorAll('input')).map(x=>x.type).slice(0,12)"))
        sys.exit(1)
