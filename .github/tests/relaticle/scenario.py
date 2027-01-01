from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import os
    fresh=True
    password=os.environ.pop('pass')
    import re
    page.goto(origin+'/app/login')
    def field(name):return page.locator('[id="form.'+name+'"]')
    def go(name):page.locator('button:visible').filter(has_text=re.compile('^\\s*'+re.escape(name)+'\\s*$')).first.click()
    field('email').fill('editor@example.org')
    page.locator('button[type=submit]:visible').first.click()
    field('password').fill(password)
    page.locator('button[type=submit]:visible').first.click()
    if fresh:
        field('name').fill('Amber Studio')
        field('name').blur()
        field('slug').fill('amber-studio')
        go('Continue')
        page.get_by_text('How did you hear about us?',exact=True).first.wait_for()
        go('Continue')
        page.wait_for_url('**/amber-studio/setup*')
        page.get_by_text("I'll add people and companies myself",exact=True).first.click()
        go("Yes, I'm sure")
        page.locator('[for$="onboarding_use_case-other"]').click()
        go('Continue')
        go('Get started')
        page.wait_for_url(re.compile('/app/amber-studio/(?!setup)'))
    else:page.wait_for_url('**/amber-studio/**')
    page.goto(origin+'/app/amber-studio/companies')
    if fresh:
        for name in ['Harbor Textiles','Willow Ceramics','Northlight Press']:
            go('New company')
            page.locator('[id="mountedActionSchema0.name"]').fill(name)
            go('Create')
            page.get_by_text(name,exact=True).first.wait_for()
    page.get_by_text('Harbor Textiles',exact=True).first.wait_for()
    def snap(name):
        page.evaluate('document.fonts.ready')
        assert password not in page.locator('body').inner_text()
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    snap('companies')
    page.get_by_text('Harbor Textiles',exact=True).first.click()
    page.locator('main').get_by_text('Harbor Textiles',exact=True).first.wait_for()
    snap('record')
    page.goto(origin+'/app/amber-studio/opportunities')
    page.get_by_text('New opportunity',exact=True).first.wait_for()
    snap('pipeline')
