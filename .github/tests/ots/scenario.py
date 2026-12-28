def verify(page, phase, fixture, version):
    from urllib.parse import urlsplit
    sample = 'The book club meets in the garden on Friday.'
    page.locator('#createSecretData').fill(sample)
    page.set_input_files('#createSecretFiles', {'name':'Reading list.txt','mimeType':'text/plain','buffer':b'Chapter one'})
    page.locator('button[type=submit]').click()
    url = page.locator('input[readonly]').input_value()
    assert urlsplit(url).netloc == urlsplit(page.url).netloc and urlsplit(url).fragment
    page.goto('about:blank')
    page.goto(url)
    show = page.get_by_text('Show me the secret!',exact=True)
    show.wait_for()
    show.click()
    assert page.locator('textarea[readonly]').input_value() == sample
    page.get_by_text('Reading list.txt',exact=False).first.wait_for()
    page.goto("about:blank")
    page.goto(url)
    show.click()
    page.locator('.alert').first.wait_for()
    assert 'This is not the secret' in page.locator('.alert').first.inner_text()
    assert not page.locator('textarea[readonly]').count()
