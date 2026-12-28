from urllib.parse import urlsplit


def verify(page, phase, fixture, version):
    note = 'Meet at the main gallery on Saturday at noon.'
    assert page.request.get('/data/index.php').status == 404
    origin = urlsplit(page.url).netloc
    page.fill('#secret', note)
    page.click('button[name=submit]')
    link = page.locator('input#copy').input_value()
    parsed = urlsplit(link)
    if parsed.scheme != 'https' or parsed.netloc != origin or not parsed.query.startswith('k='):
        raise RuntimeError('Unexpected message origin')
    def reveal():
        page.goto(link)
        page.locator('#form-div button[type=submit]').click()
    try:
        reveal()
        if page.locator('textarea#copy').input_value() != note:
            raise RuntimeError()
        reveal()
        page.get_by_text('This secret can not be found!', exact=True).wait_for()
    except Exception:
        raise RuntimeError('Single-use message check failed') from None
