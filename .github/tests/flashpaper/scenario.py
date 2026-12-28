from urllib.parse import urlsplit


def verify(page, phase, fixture, version):
    note = 'Meet at the main gallery on Saturday at noon.'
    assert page.request.get('/data/index.php').status == 404
    origin = urlsplit(page.url).netloc
    import os
    from pathlib import Path
    path = Path(os.environ['RUNNER_TEMP']) / 'diary'
    path.mkdir(exist_ok=True)
    page.set_viewport_size(dict(width=1600, height=800))
    def shot(n):
        page.wait_for_timeout(450)
        page.screenshot(path=path / f'{n}.png')
    page.fill('#secret', note)
    shot(1)
    page.click('button[name=submit]')
    link = page.locator('input#copy').input_value()
    parsed = urlsplit(link)
    if parsed.scheme != 'https' or parsed.netloc != origin or not parsed.query.startswith('k='):
        raise RuntimeError('Unexpected message origin')
    def reveal():
        page.emulate_media(color_scheme="dark")
        page.goto(link)
        page.locator("#form-div button[type=submit]").wait_for()
        shot(2)
        page.locator('#form-div button[type=submit]').click()
    try:
        reveal()
        if page.locator('textarea#copy').input_value() != note:
            raise RuntimeError()
        shot(3)
        reveal()
        page.get_by_text('This secret can not be found!', exact=True).wait_for()
    except Exception:
        raise RuntimeError('Single-use message check failed') from None
