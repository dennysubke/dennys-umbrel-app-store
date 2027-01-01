import re


def verify(page,phase,fixture,version):
    assert version=='1.9.0'
    origin=page.evaluate('location.origin')
    diagram=fixture/'diagram-id'
    if phase!='install':
        key=diagram.read_text()
        assert re.fullmatch('[a-f0-9-]{36}',key)
        page.goto(origin+'/editor/diagrams/'+key)
        page.get_by_text('blog_posts',exact=True).first.wait_for()
        page.get_by_text(re.compile('^table_')).first.wait_for()
        return
    page.goto(origin+'/templates')
    blog=page.get_by_text('Blog database schema',exact=True)
    blog.wait_for()
    target=blog.locator('..').locator('button')
    with page.expect_popup() as popup:target.click()
    editor=popup.value
    editor.get_by_text('users',exact=True).first.wait_for()
    editor.get_by_text('blog_posts',exact=True).first.wait_for()
    editor.evaluate('document.fonts.ready')
    editor.get_by_text('users',exact=True).first.click()
    editor.get_by_text('Add column',exact=True).first.wait_for()
    editor.get_by_text('Add table',exact=True).first.click()
    editor.get_by_text(re.compile('^table_')).first.wait_for()
    editor.keyboard.press('Control+s')
    editor.wait_for_url('**/editor/diagrams/*')
    editor.reload()
    editor.get_by_text(re.compile('^table_')).first.wait_for()
    diagram.write_text(editor.url.rsplit('/',1)[1])
