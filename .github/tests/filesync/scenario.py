def verify(page, phase, fixture, version):
    from urllib.parse import urlsplit
    from pathlib import Path
    assert page.request.get('/healthz').ok
    page.goto('/')
    page.locator('#room').wait_for()
    page.wait_for_function("() => !!document.querySelector('#share-link').dataset.link")
    invite = page.locator('#share-link').get_attribute('data-link')
    assert urlsplit(invite).netloc == urlsplit(page.url).netloc
    receiver = page.context.new_page()
    # Use the upstream blob sink in headless CI instead of a native file picker.
    from urllib.parse import urlunsplit
    parts = urlsplit(invite)
    receiver.goto(urlunsplit(parts._replace(query=(parts.query + '&sink=blob').lstrip('&'))))
    receiver.locator('#room').wait_for()
    page.locator('#status-dot.ok').wait_for()
    data = b'Pack the tripod and the spare battery.\n'
    page.set_input_files('#file-input', {'name': 'Packing list.txt', 'mimeType': 'text/plain', 'buffer': data})
    row = receiver.locator('#files li.file').first
    with receiver.expect_download(timeout=60000) as event:
        row.locator('[data-act="download"]').click()
    assert Path(event.value.path()).read_bytes() == data

    if phase == 'restart':
        import os
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        for tab in (page, receiver):
            tab.set_viewport_size({'width': 1300, 'height': 820})
        for filename, body in [('Route notes.md', b'# Lakeside walk'), ('Weekend plans.txt', b'Meet by the pier'), ('Timetable.csv', b'Time,Stop\n10:30,Pier')]:
            page.set_input_files('#file-input', {'name': filename, 'mimeType': 'text/plain', 'buffer': body})
        receiver.get_by_text('Timetable.csv').first.wait_for()
        for tab, file in [(receiver,'01'), (page,'04')]:
            tab.wait_for_timeout(600)
            tab.screenshot(path=path / (file+'.png'), full_page=True, mask=[tab.locator('#qr-box'),tab.locator('#share-link')], mask_color='#e1e6ef')
        page.locator('#messages-btn').click()
        for line in ['Meet at the pier at ten?', 'I shared the route notes and the timetable.']:
            page.locator('#text-input').fill(line)
            page.locator('#text-send').click()
        receiver.locator('#messages-btn').click()
        receiver.locator('#text-input').fill('Sounds good! I will bring the camera.')
        receiver.locator('#text-send').click()
        page.locator('#texts').get_by_text('Sounds good!', exact=False).first.wait_for()
        page.locator('#messages-dialog').screenshot(path=path/'02.png')
        page.keyboard.press('Escape')
        page.locator('#password-btn').click()
        page.locator('#password-dialog').screenshot(path=path/'03.png')
