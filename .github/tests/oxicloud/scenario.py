from playwright.sync_api import expect

def access(p,pw,fresh):
    get=p.locator
    if fresh:
        get('#setup-email').fill('studio@example.org')
        for field in ('password','confirm'):
            get('#setup-'+field).fill(pw)
        get('form.auth-form button[type=submit]:visible').click()
    get('#login-username').fill('admin',timeout=45000)
    get('#login-password').fill(pw)
    get('form.auth-form button[type=submit]:visible').click()
    expect(get('.add-dropdown > button')).to_be_visible(timeout=45000)

def folder(p,name):
    get=p.locator
    get('.add-dropdown > button').click()
    p.locator('.add-dropdown').get_by_role('button',name='New folder',exact=True).click()
    get('input.dlg-input').fill(name)
    get('button[form="dialog-form"][type=submit]').click()
    expect(p.get_by_text(name,exact=True)).to_be_visible(timeout=15000)

def verify(p,phase,fixture,version):
    import sys,traceback
    from pathlib import Path
    pw='Oc!7'+sys.stdin.readline().strip()
    assert len(pw)>32 and version=='0.10.1'
    p.set_viewport_size({'width':1360,'height':820})
    out=Path('diagnostics');out.mkdir(exist_ok=True)
    try:
        # Let the root layout finish worker activation and its one-time reload.
        p.locator('form.auth-form').wait_for()
        p.locator('#app-splash,.app-splash').first.wait_for(state='hidden')
        assert p.evaluate('!!navigator.serviceWorker.controller')
        assert p.evaluate("""navigator.serviceWorker.controller.scriptURL ===
            location.origin + '/service-worker.js' && navigator.serviceWorker.controller.state === 'activated'""")
        print(phase,'OxiCloud worker active, splash hidden, auth form visible')
        access(p,pw,phase=='install')
        print(phase,'signed in')
        names=['Alpine trails','Blue hour','Coastal walks','Field notes','Night skies','Outtakes']
        name='Route notes.txt'
        data=b'Cross the ridge at sunrise. Bring two flasks.\n'
        if phase=='install':
            for title in names: folder(p,title)
            p.reload()
        for title in names: expect(p.get_by_text(title,exact=True)).to_be_visible()
        print(phase,'all six folders visible')
        if phase=='install':
            p.mouse.move(8,8)
            p.evaluate('document.fonts.ready')
            p.screenshot(path=out/'library.png',animations='disabled')
            p.locator('input[type=file][multiple]:not([webkitdirectory])').set_input_files({'name':name,'mimeType':'text/plain','buffer':data})
        file=p.locator('.file-item').filter(has=p.get_by_text(name,exact=True))
        expect(file).to_be_visible()
        print(phase,'file visible')
        file.click(button='right')
        with p.expect_download() as downloaded:
            p.locator('.ctx-menu a[download]').click()
        assert downloaded.value.path().read_bytes()==data
        print(phase,'original bytes verified:',len(data))
    except Exception as exc:
        print('boot',p.evaluate("[!!navigator.serviceWorker.controller,!!document.querySelector('#app-splash'),document.forms.length]"))
        worker=p.request.get('/service-worker.js',max_redirects=0)
        print('worker',worker.status,'javascript' in worker.headers.get('content-type',''))
        print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
        p.screenshot(path=out/'panes.png',mask=[p.locator('input,textarea,code,[role=alert],pre,canvas,form p')])
        raise AssertionError('OxiCloud workflow failed') from None
