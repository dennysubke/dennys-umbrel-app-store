from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    password=secrets.token_hex(18)+'Q1!'
    fresh=True
    if fresh:
        page.goto('/setup/welcome',wait_until='domcontentloaded')
        locale=page.locator('#setup-locale-select')
        if locale.input_value()!='en':
            with page.expect_navigation(wait_until='domcontentloaded'):
                locale.select_option('en')
        page.locator('a[href="/setup/admin"]').click()
        page.fill('#display_name','Reel Club')
        page.fill('#password_confirm',password)
    else:
        page.goto('/login',wait_until='domcontentloaded')
    page.fill('#email','cinema@example.org')
    page.fill('#password',password)
    with page.expect_navigation(wait_until='domcontentloaded'):
        page.locator('form:has(#password) button[type=submit]').click()
    page.goto('/admin/settings',wait_until='domcontentloaded')
    for name in ('services','display','languages','backup'):
        page.locator(f'a[data-settings-nav="section-{name}"]').click()
        page.locator('#section-'+name).wait_for()
        page.evaluate('document.fonts.ready')
        assert not page.locator('input[type=password]:visible').count()
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    browser.close()
