from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import os,re
    from playwright.sync_api import expect
    api=page.context.request
    auth={'Authorization':'Bearer '+os.environ.pop('LITELLM_MASTER_KEY')}
    for name,limit in [('Editorial',100),('Translation',250),('Prototyping',50),('Internal Search',150)]:
        resp=api.post(origin+'/budget/new',headers=auth,data={'budget_id':name,'max_budget':limit,'tpm_limit':limit*500,'rpm_limit':limit,'budget_duration':'30d'},max_redirects=0)
        assert resp.ok,resp.status
    page.goto('/ui/login/',wait_until='domcontentloaded')
    page.locator('input[autocomplete=username]:visible').fill('admin')
    field=page.locator('input[type=password]:visible')
    field.fill(os.environ.pop('UI_PASSWORD'))
    page.locator('button[type=submit]:visible').click()
    field.wait_for(state='hidden')
    page.wait_for_url(re.compile('/ui/(?!login).*'),wait_until='domcontentloaded')
    page.goto('/ui/budgets/',wait_until='domcontentloaded')
    page.get_by_text('Editorial',exact=True).first.wait_for()
    page.get_by_text('Translation',exact=True).first.wait_for()
    page.evaluate('document.fonts.ready')
    page.screenshot(path='screens/budgets.png',animations='disabled')
    browser.close()
