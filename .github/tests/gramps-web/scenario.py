def capture(p,mode,shot):
    p.locator('#username input').first.wait_for(timeout=45000)
    p.evaluate('document.fonts.ready')
    shot('owner')
    print('control counts',[(k,p.locator('#'+k+' input').count()) for k in ('username','password','password2','email','full_name','tree_name')])
    print('submit',p.locator('md-filled-button').filter(has_text='Submit').count())
