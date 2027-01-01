from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import os
    password=os.environ.pop('FIRST_ADMIN')
    create=sys.argv[2]=='create'
    page.goto('/login')
    page.locator('#username').fill('admin@example.org')
    page.locator('#password').fill(password)
    page.locator('button[type=submit]').click()
    page.wait_for_url('**/')
    if create:
        page.goto('/locations/new')
        page.get_by_label('Name',exact=True).fill('Stone Cellar')
        page.get_by_role('button',name='Save',exact=True).click()
        page.wait_for_url('**/locations')
    else:
        page.goto('/locations')
    page.get_by_text('Stone Cellar',exact=True).first.wait_for()
    if not create:
        for path in ['wines/new']:
            page.goto('/'+path)
            if path=='wines/new':
                page.get_by_label('Name',exact=True).fill('Cuvée des Collines')
                for field,option in [('Type','Red'),('Region','Bordeaux')]:
                    page.get_by_role('group').filter(has_text=field).get_by_role('combobox').click()
                    page.get_by_role('option',name=option,exact=True).click()
                page.get_by_role('group').filter(has_text='Grapes').get_by_role('button').click()
                page.get_by_role('option',name='Cabernet Sauvignon',exact=True).click()
                page.keyboard.press('Escape')
                page.get_by_text('Cabernet Sauvignon',exact=True).first.wait_for()
                page.get_by_text('Loading...',exact=True).first.wait_for(state='hidden')
            else:
                page.locator('tbody tr').nth(3).wait_for()
            page.evaluate('document.fonts.ready')
            page.screenshot(path='screens/'+path.split('/')[0]+'.png',animations='disabled')
    browser.close()
