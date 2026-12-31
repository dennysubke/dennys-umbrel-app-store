from playwright.sync_api import expect

def access(p,pw,fresh):
    get=p.get_by_test_id
    if fresh:
        get('login-setup-email-input').fill('studio@example.org')
        for field in ('password','confirm'):
            get('login-setup-'+field+'-input').fill(pw)
        get('login-setup-submit-btn').click()
    get('login-username-input').fill('admin',timeout=45000)
    get('login-password-input').fill(pw)
    get('login-submit-btn').click()
    expect(get('files-add-btn')).to_be_visible(timeout=45000)

def folder(p,name):
    get=p.get_by_test_id
    get('files-add-btn').click()
    get('files-new-folder-btn').click()
    get('dialog-host-prompt-input').fill(name)
    get('dialog-host-submit-btn').click()
    expect(get(name)).to_be_visible(timeout=15000)

def capture(p,mode,shot):
    import secrets
    access(p,'Oc!7'+secrets.token_hex(18),True)
    get=p.get_by_test_id
    for name in ['Alpine trails','Blue hour','Coastal walks','Field notes','Night skies','Outtakes','Old edits','Test prints']:
        folder(p,name)
    for name in ['Alpine trails','Field notes','Night skies']:
        row=get(name)
        row.hover()
        with p.expect_response(lambda r:'/api/favorites' in r.url and r.request.method=='POST' and r.ok):
            row.locator('[data-testid^="resource-list-favorite-"]').click()
    p.mouse.move(8,8)
    shot('1')
    for name in ['Outtakes','Old edits','Test prints']:
        get(name).click(button='right')
        for _ in range(2): get('files-ctx-delete-item').click()
        expect(get(name)).to_have_count(0)
    p.goto('/favorites')
    expect(get('Alpine trails')).to_be_visible(timeout=15000)
    shot('2')
    p.goto('/trash')
    expect(p.get_by_text('Outtakes',exact=True).first).to_be_visible(timeout=15000)
    shot('3')
