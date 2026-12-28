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
