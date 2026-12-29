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
    if phase == 'install':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1250, 'height': 598})
        for n, url in enumerate(['/', '/panel/dashboard', '/panel/setting', '/publish', '/zen'], 1):
            page.goto(url)
            page.wait_for_timeout(2700)
            if n == 1:
                hide = page.get_by_text('Hide', exact=True).first
                if hide.is_visible():
                    hide.click()
            if n == 4:
                field = page.locator('textarea:visible').first
                if field.is_visible():
                    field.fill('A kingfisher landed on the alder just before sunset. One bright call, a flash of blue and then only circles on the water.')
                    field.blur()
            page.wait_for_timeout(800)
            page.screenshot(path=path / f'{n}.png', animations='disabled')
