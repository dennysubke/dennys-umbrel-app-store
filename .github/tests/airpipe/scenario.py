def verify(page, phase, fixture, version):
    from urllib.parse import urlsplit
    from pathlib import Path
    origin = urlsplit(page.url)
    page.goto(origin.scheme + '://' + origin.netloc + '/send')
    assert page.evaluate('window.isSecureContext')
    page.locator('#dropzone').wait_for()
    limits = page.request.get('/health').json()
    assert limits['max_upload_bytes'] == (64 if phase == 'install' else 32) * 1048576
    assert limits['expiry_seconds'] == 600
    payload = b'Harbor walk: start at the lighthouse.\n' * 1024
    page.set_input_files('#fileinput', {'name':'Harbor walk.txt','mimeType':'text/plain','buffer':payload})
    page.locator('#done').wait_for()
    link = page.locator('#share-url').inner_text()
    assert urlsplit(link).netloc == origin.netloc and urlsplit(link).path.startswith('/d/')
    with page.expect_download() as download:
        page.goto(link)
    assert Path(download.value.path()).read_bytes() == payload
    page.locator('#complete').wait_for()
