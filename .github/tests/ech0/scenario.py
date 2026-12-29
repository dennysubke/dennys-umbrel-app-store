import secrets

from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.context.request

    def post(path, payload, headers=None):
        response = api.post('/api/' + path, data=payload, headers=headers or {})
        assert response.ok, (path, response.status)
        result = response.json()
        assert result.get('code') == 1, (path, result.get('error_code'))
        return result.get('data')

    key = fixture / 'local-owner'
    if phase == 'install':
        key.touch(mode=0o600, exist_ok=False)
        key.write_text(secrets.token_hex(12) + 'Az7!')
    account = dict(username='Robin', password=key.read_text())
    if phase == 'install':
        post('init/owner', dict(**account, email='robin@example.org', locale='en-US',
                                site_title='Island Notes'))
    token = post('login', account)['access_token']
    settings = api.get('/api/settings', headers={'Authorization': 'Bearer ' + token})
    assert settings.json()['data']['allow_register'] is False
    title = 'The first ferry has left the harbour'
    if phase == 'install':
        entries = [
            ('Studio', 'Three new cyanotypes are drying on the line. The one with the sea fern has turned a deep indigo.'),
            ('Walks', 'The path above the cliffs is open again. Take the wooden steps by the old signal station.'),
            ('Tides', title + '. A pair of gannets is following its wake into the morning mist.'),
        ]
        for tag, text in entries:
            post('echo', {'content': text, 'private': False, 'tags': [{'name': tag}]},
                 {'Authorization': 'Bearer ' + token})
    page.goto('/')
    expect(page.locator('body')).to_contain_text(title)
