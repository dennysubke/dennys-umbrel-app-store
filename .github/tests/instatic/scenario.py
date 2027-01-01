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
    snap('letter')
    page.goto('/admin/site')
    panel=page.get_by_role('complementary',name='Explorer')
    op=page.get_by_role('button',name='Open Explorer panel')
    try: panel.or_(op).first.wait_for(timeout=15000)
    except Exception:
        snap('layout')
        raise
    if not panel.is_visible(): op.click()
    tab=panel.get_by_role('button',name='Site',exact=True)
    if tab.get_attribute('aria-pressed')!='true': tab.click()
    page.get_by_role('button',name='New page',exact=True).click()
    dlg=page.get_by_role('dialog',name='New page')
    dlg.get_by_label('Name').fill('Spring catalogue')
    dlg.get_by_label('Slug').fill('spring')
    snap('draft')
    dlg.get_by_role('button',name='Create').click()
    page.get_by_role('treeitem',name='Open page Spring catalogue').wait_for()
    snap('created')
    browser.close()
