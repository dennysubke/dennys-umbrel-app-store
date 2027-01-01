from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import os
    password=os.environ.pop('FIRST_ADMIN')
    page.goto('/en/login',wait_until='domcontentloaded')
    page.fill('[name=_username]','admin')
    page.fill('[name=_password]',password)
    page.locator('form:has([name=_password]) button[type=submit]').click()
    page.wait_for_function("!location.pathname.endsWith('/login')")
    def snap(name):
        page.evaluate('document.fonts.ready')
        assert not page.locator('input[type=password]:visible').count()
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    page.goto('/en/category/new')
    page.locator('input[name$="[name]"]:visible').first.fill('Film capacitors')
    snap('category')
    page.goto('/en/tools/builtin_footprints')
    page.locator('.footprint-gallery-heading').first.wait_for()
    snap('footprints')
    page.goto('/en/tools/reel_calc',wait_until='load')
    for key,value in [('dia_inner','60'),('dia_outer','165'),('tape_thick','0.6'),('part_distance','4')]:
        page.fill('#reel_'+key,value)
        page.locator('#reel_'+key).press('Tab')
    snap('reel')
    page.goto('/en/part/new')
    page.locator('input[name$="[name]"]:visible').first.fill('100 nF film capacitor')
    snap('part')
    browser.close()
