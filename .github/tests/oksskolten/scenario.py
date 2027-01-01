from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    fresh=True
    password=secrets.token_hex(18)+'!Q7'
    page.goto('/')
    page.locator('input[type=email]').fill('reader@example.org')
    page.locator('input[type=password]').first.fill(password)
    if fresh:
        page.locator('input[type=password]').nth(1).fill(password)
    with page.expect_response(lambda r:r.url.endswith('/api/auth/setup' if fresh else '/api/auth/login') and r.request.method=='POST') as result:
        page.locator('button[type=submit]').click()
    assert result.value.ok, result.value.status
    page.locator('input[type=email]').wait_for(state='detached')
    assert page.evaluate("!!localStorage.getItem('auth_token')")
    page.evaluate("localStorage.setItem('show-thumbnails','off')")
    def shot(name,text):
        page.get_by_text(text,exact=False).filter(visible=True).first.wait_for()
        page.evaluate('document.fonts.ready')
        page.wait_for_timeout(650)
        page.screenshot(path='screens/'+name+'.png')
    page.goto('/inbox')
    shot('inbox','Where the glacier')
    page.get_by_text('Where the glacier').first.click()
    shot('reader','Just before sunrise')
    page.goto('/bookmarks')
    shot('saved','A closer look')
    page.goto('/settings/appearance')
    shot('settings','Appearance')
