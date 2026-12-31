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

def capture(p,mode,shot):
    import secrets
    access(p,'Oc!7'+secrets.token_hex(18),True)
    get=lambda name:p.locator('.file-item').filter(has=p.get_by_text(name,exact=True))
    for name in ['Alpine trails','Blue hour','Coastal walks','Field notes','Night skies','Outtakes','Old edits','Test prints']:
        folder(p,name)
    for name in ['Alpine trails','Field notes','Night skies']:
        row=get(name)
        row.hover()
        with p.expect_response(lambda r:'/api/favorites' in r.url and r.request.method=='POST' and r.ok):
            row.locator('.favorite-star').click()
    p.mouse.move(8,8)
    shot('1')
    for name in ['Outtakes','Old edits','Test prints']:
        get(name).click(button='right')
        for _ in range(2): p.locator('.ctx-menu .menu-item--danger').click()
        expect(get(name)).to_have_count(0)
    p.goto('/favorites')
    expect(p.get_by_text('Alpine trails',exact=True)).to_be_visible(timeout=15000)
    shot('2')
    p.goto('/trash')
    expect(p.get_by_text('Outtakes',exact=True).first).to_be_visible(timeout=15000)
    shot('3')
