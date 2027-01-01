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
    page.goto('/en/tools/reel_calc',wait_until='load')
    for key,value in [('dia_inner','60'),('dia_outer','165'),('tape_thick','0.6'),('part_distance','4')]:
        page.fill('#reel_'+key,value)
        page.locator('#reel_'+key).press('Tab')
    page.locator('button[data-action*="updateReelCalc"]').click()
    page.wait_for_function("document.querySelector('#result_amount').textContent.trim()==='7731'")
    page.screenshot(path='screens/count.png',animations='disabled')
    page.goto('/en/category/new')
    page.locator('input[name$="[name]"]:visible').first.fill('Film capacitors')
    with page.expect_response(lambda r:r.request.method=='POST' and '/category/' in r.url) as saved:
        page.locator('button[name$="[save]"]:visible').first.click()
    assert saved.value.status in (200,302,303)
    print('category status',saved.value.status)
    page.wait_for_load_state('load')
    print('validation errors',page.locator('.invalid-feedback:visible,.alert-danger:visible').count())
    browser.close()
