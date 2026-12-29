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
