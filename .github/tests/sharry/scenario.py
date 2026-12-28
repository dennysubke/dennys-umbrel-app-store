import os


def verify(page, phase, fixture, version):
    api = page.request
    page.goto('/')
    page.locator('input[type=password]').first.wait_for()
    root = '/api/v2/'
    login = api.post(root + 'open/auth/login', data={'account': 'admin', 'password': os.environ.pop('SHARRY_TEST_PASS')}).json()
    assert login['success'] and login['admin']
    headers = {'Sharry-Auth': login['token']}
    data = b'Workshop notes: finish the field guide.\n'
    marker = fixture / 'share-id'
    if phase == 'install':
        share = api.post(root + 'sec/upload', headers=headers, multipart={
            'file': {'name': 'Notes.txt', 'mimeType': 'text/plain', 'buffer': data}
        }).json()
        assert share['success']
        marker.write_text(share['id'])
    url = root + 'sec/share/' + marker.read_text()
    details = api.get(url, headers=headers).json()
    file_id = details['files'][0]['id']
    assert api.get(url + '/file/' + file_id, headers=headers).body() == data
