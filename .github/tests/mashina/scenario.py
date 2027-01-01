from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    page.goto('/')
    page.locator('.language-picker select:visible').first.select_option('en')
    page.get_by_role('button',name='Explore the demo garage').click()
    page.get_by_role('heading',name='Volvo XC60',exact=True).first.wait_for()
    def shot(name):
        page.evaluate('document.fonts.ready')
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    shot('garage')
    for menu,label in [('Analytics','Monthly expenses'),('Documents','Important documents, always close')]:
        page.locator('.sidebar').get_by_role('button',name=menu,exact=True).click()
        page.get_by_role('heading',name=label).first.wait_for()
        shot(menu.lower())
    browser.close()
