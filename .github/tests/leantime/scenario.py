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
        email='studio@example.org'
        def fill(name,text):
            page.locator('[name="'+name+'"]:visible').first.fill(text)
        if create:
            print('install')
            page.goto('/install')
            for name,value in [('email',email),('firstname','Avery'),('lastname','Lane'),('company','Birch Studio')]:
                fill(name,value)
            page.locator('[name=installAction]').click()
            print('account')
            fill('name','Avery Lane')
            fill('jobTitle','Designer')
            fill('password',password)
            page.locator('[name=createAccount]').click()
            print('preferences')
            page.locator('[name=skip]').click()
            page.wait_for_function("!location.pathname.includes('userInvite')")
        else:
            page.goto('/auth/login')
        if '/auth/login' in page.url:
            fill('username',email)
            fill('password',password)
            page.locator('form#login [name=login]').click()
            page.wait_for_function("!location.pathname.includes('/auth/login')")
        if create:
            print('client')
            page.goto('/clients/newClient')
            fill('name','Copper Finch Press')
            fill('city','Portland')
            page.locator('#save').click()
            page.wait_for_url('**/clients/showClient/**')
        page.goto('/clients/showAll')
        page.get_by_text('Copper Finch Press',exact=False).first.wait_for()
        for path in ['clients/showAll','tickets/showKanban','dashboard/home','projects/showAll','tickets/roadmap','tickets/showProjectCalendar']:
            print(path)
            page.goto('/'+path,wait_until='load')
            page.evaluate('document.fonts.ready')
            page.wait_for_function('!window.jQuery || jQuery.active===0')
            page.screenshot(path='screens/'+path.split('/')[1]+path.split('/')[0]+'.png',animations='disabled')
        browser.close()
    except Exception as exc:
        print(type(exc).__name__,exc.__traceback__.tb_lineno,page.evaluate("Array.from(document.querySelectorAll('input,button')).map(x=>x.name).filter(x=>/^[a-zA-Z]{2,20}$/.test(x)).slice(0,20)"))
        sys.exit(1)
