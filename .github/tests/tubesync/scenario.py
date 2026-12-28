def verify(page, phase, fixture, version):
    page.goto('/')
    page.get_by_role('heading', name='Dashboard', exact=True).wait_for()
    page.goto('/source-validate')
    form = page.locator('form[action*=source-validate]')
    form.wait_for()
    # Submit no URL: exercise proxy origin and CSRF checks without contacting YouTube.
    with page.expect_response(lambda r: r.request.method == 'POST') as pending:
        form.evaluate('(f) => HTMLFormElement.prototype.submit.call(f)')
    assert pending.value.status == 200
    page.goto('/services')
    page.get_by_role('heading', name='Services', exact=True).wait_for()
