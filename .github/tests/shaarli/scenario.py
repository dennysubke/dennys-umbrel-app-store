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
    if phase == 'restart':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1320, 'height': 630})
        note('Seed swap in April', 'Save the extra bean seeds for the community garden.', 'seeds gardening calendar')
        note('The windowsill experiment', 'Compare germination times for basil in water and soil.', 'herbs gardening seeds research')
        note('Sketchbook ideas', 'Draw one leaf every week and label its changing colors.', 'drawing projects gardening')
        note('A quiet corner for bees', 'Leave the lavender flowers for pollinators until the end of summer.', 'gardening bees lavender flowers')
        for idx,url in enumerate(('/', '/tags/list', '/admin/shaare?post='), 1):
            page.goto(url)
            if idx == 3:
                page.locator('[name=lf_title]').fill('Making a rain gauge')
                page.locator('[name=lf_description]').fill('Record the rainfall each morning before watering the seedlings.')
                page.locator('[name=lf_tags]').fill('weather projects gardening')
                page.locator('[name=lf_title]').focus()
            page.wait_for_timeout(650)
            page.screenshot(path=path/f'0{idx}.png')
