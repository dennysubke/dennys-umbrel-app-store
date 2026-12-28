def verify(page, phase, fixture, version):
    from urllib.parse import urljoin
    page.get_by_text('All Feeds', exact=True).first.wait_for()
    client = page.context.request
    path = urljoin(page.url, '/api/folders')
    headers = {'X-Requested-By':'yarr'}
    if phase == 'install':
        created = client.post(path, headers=headers, data={'title':'Field Notes'})
        assert created.ok and created.json()['title'] == 'Field Notes'
    folders = client.get(path, headers=headers)
    assert folders.ok and any(f['title'] == 'Field Notes' for f in folders.json())
    page.reload()
    page.get_by_text('Field Notes', exact=True).first.wait_for()
