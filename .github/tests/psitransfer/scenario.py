def verify(page, phase, fixture, version):
    from urllib.parse import urlsplit
    from pathlib import Path
    marker = fixture / 'transfer'
    import os
    path = Path(os.environ['RUNNER_TEMP']) / 'diary'
    path.mkdir(exist_ok=True)
    page.set_viewport_size({'width': 1230, 'height': 595})
    page.goto('/')
    page.locator('#uploadBtn').wait_for(state='attached')
    data = b'Gather at the observatory at 9 PM.\n'
    if phase == 'install':
        page.set_input_files('#fileInput', [
            {'name': 'Field notes.txt', 'mimeType': 'text/plain', 'buffer': data},
            {'name': 'Equipment.csv', 'mimeType': 'text/csv', 'buffer': b'Item,Quantity\nTripod,2\n'},
            {'name': 'Night sky.md', 'mimeType': 'text/markdown', 'buffer': b'# Night sky\nLook for Orion.'}])
        page.select_option('#retention', '3600')
        page.locator('.upload-files input[type=text]').first.fill('Observing session')
        page.locator('#password').blur()
        page.screenshot(path=path/'01.png')
        page.click('#uploadBtn')
        link = page.locator('.share-link a').first
        link.wait_for()
        marker.write_text(urlsplit(link.inner_text().strip()).path)
    page.goto(marker.read_text())
    row = page.locator('table.files tr').filter(has_text='Field notes.txt').first
    row.wait_for()
    with page.expect_download() as event:
        row.click()
    assert Path(event.value.path()).read_bytes() == data
    if phase == 'restart':
        page.wait_for_timeout(600)
        page.screenshot(path=path/'02.png')
        row.locator('a[title*="review"]').first.click()
        page.wait_for_timeout(1200)
        page.screenshot(path=path/'03.png')
