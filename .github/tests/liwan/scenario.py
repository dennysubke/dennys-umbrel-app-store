import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/login')
    page.locator('[name=username]').fill('admin')
    page.locator('[name=password]').fill(os.environ.pop('INITIAL_LOGIN'))
    with page.expect_navigation():
        page.locator('button[type=submit]').click()
    root = '/api/dashboard/'
    api = page.request
    if phase == 'install':
        entity = {'id': 'atlas', 'displayName': 'Flight atlas', 'projects': []}
        project = {'displayName': 'Migration routes', 'visibility': 'private', 'entities': ['atlas']}
        assert api.post(root + 'entity', data=entity).ok
        assert api.post(root + 'project/routes', data=project).ok
    assert 'Migration routes' in api.get(root + 'projects').text()
    # Exercise an ordinary browser event fixture; automation traffic is not a pageview.
    visitor = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64; rv:135.0) Gecko/20100101 Firefox/135.0'}
    guest = page.context.browser.new_context(base_url=page.evaluate('location.origin'))
    try:
        assert guest.request.get('/script.js', max_redirects=0).ok
        event = {'entity_id': 'atlas', 'name': 'pageview', 'url': 'https://atlas.example.org/swifts'}
        assert guest.request.post('/api/event', data=event, headers=visitor, max_redirects=0).ok
        assert guest.request.get(root + 'projects', max_redirects=0).status in (301, 302, 303, 307, 308)
    finally:
        guest.close()
    page.goto('/p/routes')
    expect(page.get_by_text('Migration routes', exact=True).first).to_be_visible()
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1330, 'height': 637})

        def shoot(n):
            page.mouse.move(0, 0)
            page.wait_for_timeout(850)
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        for i, bird in enumerate(['swifts', 'storks', 'cranes', 'geese', 'terns', 'swifts', 'cranes']):
            event.update(url='https://atlas.example.org/' + bird, referrer='https://birds.example.org/')
            assert api.post('/api/event', data=event, headers=visitor).ok
        page.wait_for_timeout(14000)
        for n, dest in enumerate(['p/routes', 'settings/projects/routes', 'settings/collection',
                                  'settings/entities/atlas', 'settings/teams'], 1):
            page.goto('/' + dest)
            page.wait_for_timeout(1400)
            shoot(n)
        page.goto('/p/routes')
        page.wait_for_timeout(1900)
        page.mouse.wheel(0, 468)
        shoot(6)
