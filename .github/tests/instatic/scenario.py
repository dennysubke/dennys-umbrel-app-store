import sys

def verify(page,phase,fixture,version):
    page.set_viewport_size({'width':1440,'height':692})
    page.goto('/admin')
    first=phase=='install'
    if first: page.get_by_label('Site name').fill('Tidal Press')
    page.locator('input[type=email]').fill('editor@example.test')
    page.locator('input[type=password]').fill(sys.stdin.readline().strip()+'!Q7')
    action='/cms/setup' if first else '/cms/login'
    with page.expect_response(lambda r:r.url.endswith(action) and r.request.method=='POST') as logged:
        page.get_by_role('button',name='Create Admin' if first else 'Sign In',exact=True).click()
    assert logged.value.ok
    page.locator('input[type=password]').wait_for(state='hidden')
    page.goto('/admin/site')
    panel=page.get_by_role('complementary',name='Explorer')
    op=page.get_by_role('button',name='Open Explorer panel')
    panel.or_(op).first.wait_for()
    if not panel.is_visible(): op.click()
    tab=panel.get_by_role('button',name='Site',exact=True)
    if tab.get_attribute('aria-pressed')!='true': tab.click()
    if first:
        page.get_by_role('button',name='New page',exact=True).click()
        dlg=page.get_by_role('dialog',name='New page')
        dlg.get_by_label('Name').fill('Spring catalogue')
        dlg.get_by_label('Slug').fill('spring')
        dlg.get_by_role('button',name='Create').click()
    page.get_by_role('treeitem',name='Open page Spring catalogue').wait_for()
    if first:
        page.get_by_text('Draft synced',exact=True).first.wait_for()
    page.goto('/admin/data')
    page.get_by_text('Spring catalogue',exact=True).first.wait_for()
