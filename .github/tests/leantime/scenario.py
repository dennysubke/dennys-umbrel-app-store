import sys


def verify(page, phase, fixture, version):
    password=sys.stdin.readline().strip()+'!Q7'
    assert version=='3.19.1' and password
    create=phase=='install'
    page.set_default_timeout(60000)
    try:
        email='studio@example.org'
        def fill(name,text):
            page.locator('[name="'+name+'"]:visible').first.fill(text)
        if create:
            print('install')
            page.goto('/install')
            for name,value in [('email',email),('firstname','Avery'),('lastname','Lane'),('company','Birch Studio')]:
                fill(name,value)
            page.locator('[name=installAction]').click()
            print('account')
            fill('name','Avery Lane')
            fill('jobTitle','Designer')
            fill('password',password)
            page.locator('[name=createAccount]').click()
            print('preferences')
            page.locator('[name=skip]').click()
            page.wait_for_function("!location.pathname.includes('userInvite')")
        else:
            page.goto('/auth/login')
        if '/auth/login' in page.url:
            fill('username',email)
            fill('password',password)
            page.locator('form#login [name=login]').click()
            page.wait_for_function("!location.pathname.includes('/auth/login')")
        if create:
            print('client')
            page.goto('/clients/newClient')
            fill('name','Copper Finch Press')
            fill('city','Portland')
            page.locator('#save').click()
            page.wait_for_url('**/clients/showClient/**')
        page.goto('/clients/showAll')
        page.get_by_text('Copper Finch Press',exact=False).first.wait_for()
        page.goto('/tickets/showKanban')
        if create:
            for column,task in [(0,'Choose cover artwork'),(2,'Proofread the spring issue'),(3,'Confirm paper samples'),(4,'Book the print studio')]:
                form=page.locator('form[data-quickadd-form]').nth(column)
                form.wait_for(state='attached')
                with page.expect_navigation(wait_until='domcontentloaded'):
                    form.evaluate("(form,title)=>{form.elements.headline.value=title; form.requestSubmit()}",task)
                page.get_by_text(task,exact=False).first.wait_for()
        page.get_by_text('Proofread the spring issue',exact=False).first.wait_for()
    except Exception as exc:
        print(type(exc).__name__,exc.__traceback__.tb_lineno)
        raise AssertionError('Workspace verification failed') from None
