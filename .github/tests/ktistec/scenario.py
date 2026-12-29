import secrets

from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.context.request
    key = fixture / 'local-owner'
    headers = {'Accept': 'application/json'}
    if phase == 'install':
        key.touch(mode=0o600, exist_ok=False)
        key.write_text(secrets.token_hex(12) + 'Az7!')
        setup = api.post('/', headers=headers, max_redirects=0,
                         data=dict(host=page.evaluate('location.origin'), site='Night Shift'))
        assert setup.status in (302, 303), ('site', setup.status)
    user = dict(username='mira', password=key.read_text())
    title = 'The first lantern is glowing'
    if phase == 'install':
        owner = api.post('/', headers=headers, data=dict(**user, name='Mira Ellis',
                         summary='Notes from the glass studio.', language='en', timezone='UTC'))
        assert owner.ok and owner.json().get('jwt'), ('owner', owner.status)
    login = api.post('/sessions', headers=headers, data=user)
    assert login.ok, ('login', login.status)
    headers['Authorization'] = 'Bearer ' + login.json()['jwt']
    if phase == 'install':
        for text in ['Saturday workshop: bring your sketches and a pair of safety glasses. #workshop',
                     'A layer of cobalt glass brings out the deep blue of a winter evening. #glass',
                     title + ' in the studio window. We used amber and copper for the panels. #glass']:
            reply = api.post('/actors/mira/outbox', headers=headers,
                             data=dict(type='Publish', content=text, visibility='public'))
            assert reply.ok, ('post', reply.status)
        for draft in ['Sketches for a new pendant light', 'How to cut a clean curve in stained glass']:
            reply = api.post('/objects', headers=headers, data=dict(content=draft))
            assert reply.ok, ('draft', reply.status)
    page.goto('/sessions')
    page.locator('input[name=username]').fill(user['username'])
    page.locator('input[name=password]').fill(user['password'])
    page.locator('input[name=password]').press('Enter')
    page.wait_for_url('**/actors/mira**')
    page.goto('/actors/mira/posts')
    expect(page.locator('body')).to_contain_text(title)
    if phase == 'install':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1250, 'height': 598})
        for n, url in enumerate(['/actors/mira/posts', '/actors/mira/drafts', '/tags/glass',
                                 '/actors/mira', '/everything'], 1):
            page.goto(url)
            page.wait_for_timeout(1700)
            page.screenshot(path=path / f'{n}.png', animations='disabled')
