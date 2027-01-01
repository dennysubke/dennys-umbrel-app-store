from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    def snap(name):
        page.evaluate('document.fonts.ready')
        assert not page.locator('input[type=password]:visible').count()
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    page.goto('/admin')
    page.get_by_label('Site name').fill('Tidal Press')
    page.locator('input[type=email]').fill('editor@example.test')
    page.locator('input[type=password]').fill(secrets.token_hex(18)+'!Q7')
    with page.expect_response(lambda r:r.url.endswith('/cms/setup') and r.request.method=='POST') as setup:
        page.get_by_role('button',name='Create Admin').click()
    print('Setup status',setup.value.status,flush=True)
    assert setup.value.ok
    page.locator('input[type=password]').wait_for(state='hidden')
    page.goto('/admin/email')
    page.get_by_role('button',name='New broadcast').first.click()
    page.get_by_label('Name, for your own list').fill('Studio notes')
    page.get_by_label('Subject').fill('Spring inks and paper samples')
    page.get_by_role('button',name='Design',exact=True).click()
    page.get_by_text('Newsletter',exact=True).click()
    page.wait_for_function("Array.from(document.querySelectorAll('iframe')).some(f=>f.contentDocument?.body?.innerText.includes('A headline worth opening'))")
    page.get_by_text('Opening the builder',exact=False).wait_for(state='hidden')
    page.get_by_role('button',name='Done',exact=True).first.wait_for()
    page.wait_for_function("Array.from(document.querySelectorAll('iframe')).filter(f=>f.contentDocument?.body?.innerText.includes('A headline worth opening')).length>=2")
    snap('letter')
    browser.close()
