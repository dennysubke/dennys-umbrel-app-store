import sys


def verify(page, phase, fixture, version):
    password=sys.stdin.readline().strip()+'!Q7'
    assert version=='0.7.1' and password
    create=phase=='install'
    origin=page.evaluate('location.origin')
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
