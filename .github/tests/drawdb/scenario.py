from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    ctx=browser.new_context(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page=ctx.new_page()
    ctx.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    def snap(name):
        view=page if name=='templates' else editor
        view.evaluate('document.fonts.ready')
        view.screenshot(path='screens/'+name+'.png',animations='disabled')
    import re
    page.goto(origin+'/templates')
    blog=page.get_by_text('Blog database schema',exact=True)
    blog.wait_for()
    snap('templates')
    target=blog.locator('..').locator('button')
    with page.expect_popup() as popup:target.click()
    editor=popup.value
    editor.get_by_text('users',exact=True).first.wait_for()
    editor.get_by_text('blog_posts',exact=True).first.wait_for()
    editor.evaluate('document.fonts.ready')
    editor.keyboard.press('Control+Alt+w')
    editor.get_by_text('100%',exact=True).first.wait_for(state='hidden')
    snap('schema')
    editor.get_by_text('users',exact=True).first.click()
    editor.get_by_text('Add column',exact=True).first.wait_for()
    snap('fields')
    editor.get_by_text('Add table',exact=True).first.click()
    editor.get_by_text(re.compile('^table_')).first.wait_for()
    editor.keyboard.press('Control+s')
    editor.wait_for_url('**/editor/diagrams/*')
    editor.reload()
    editor.get_by_text(re.compile('^table_')).first.wait_for()
