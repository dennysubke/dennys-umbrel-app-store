def verify(page, phase, fixture, version):
    import xml.etree.ElementTree as ET
    api = page.context.request
    if phase == 'install':
        page.get_by_role('button', name='Add Newsletter').first.click()
        page.get_by_placeholder('Enter newsletter name').fill('Field Notes')
        page.get_by_placeholder('my-custom-url').fill('field')
        page.get_by_placeholder('Enter email address').fill('notes@example.org')
        page.get_by_role('button', name='Register Newsletter').click()
    page.get_by_text('Field Notes', exact=True).first.wait_for()
    item = api.get('/api/newsletters').json()[0]
    assert item['slug'] == 'field'
    if phase == 'install':
        response = api.post('/api/newsletters/' + item['id'] + '/entries', data={
            'subject': 'Spring fieldwork', 'message_id': 'spring@example.org',
            'body': 'Notes from the garden', 'received_at': '2026-04-15T10:00:00Z'})
        assert response.ok
    for feed in ('field', 'all'):
        response = api.get('/api/feeds/' + feed)
        assert response.ok and 'application/atom+xml' in response.headers['content-type']
        entry = ET.fromstring(response.body()).find('{http://www.w3.org/2005/Atom}entry')
        assert 'Spring fieldwork' in entry.findtext('{http://www.w3.org/2005/Atom}title')
