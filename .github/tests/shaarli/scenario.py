import os


def verify(page, phase, fixture, version):
    password = os.environ.pop('APP_TEST_PASS')
    if phase == 'install':
        page.locator('[name=setlogin]').fill('reader')
        page.locator('[name=setpassword]').fill(password)
        page.locator('#title').fill('Digital garden')
        for selector in ('#update', '#enableApi'):
            page.locator(selector).evaluate('(el)=>{if(el.checked)el.click()}')
        page.locator('#installform [type=submit]').click()
    else:
        page.goto('/login')
    page.locator('input[name=login]:visible').first.fill('reader')
    page.locator('input[name=password]:visible').first.fill(password)
    page.locator('form[name=loginform] [type=submit]:visible').first.click()
    page.locator('#shaarli-menu-shaare').first.wait_for(state='attached')

    def note(title, text, tags):
        page.goto('/admin/shaare?post=')
        page.locator('[name=lf_title]').fill(title)
        page.locator('[name=lf_description]').fill(text)
        page.locator('[name=lf_tags]').fill(tags)
        page.locator('[name=lf_private]').evaluate('(el)=>{if(!el.checked)el.click()}')
        page.locator('#button-save-edit').click()
        page.locator('#button-save-edit').wait_for(state='detached')

    name = 'Planning a pocket garden'
    if phase == 'install':
        note(name, 'Start with mint and basil on the kitchen windowsill.', 'gardening herbs projects')
    page.goto('/')
    assert name in page.locator('body').inner_text()
