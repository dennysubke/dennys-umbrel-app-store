from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.context.request
    origin = page.evaluate('location.origin')
    response = api.get('/servers.json')
    assert response.ok and 'no-store' in response.headers['cache-control']
    server = response.json()[0]
    assert server['url'] == origin + '/s'
    headers = {'X-Api-Key': server['apiKey']}
    endpoint = '/s/rest/v3/short-urls'
    assert api.get(endpoint).status in (401, 403)
    links = [('trail', 'Trail maps', 'Outdoors', 'https://www.openstreetmap.org/'),
             ('guide', 'Visitor guide', 'Travel', 'https://en.wikivoyage.org/wiki/Main_Page'),
             ('weather', 'Weather forecast', 'Outdoors', 'https://www.weather.gov/'),
             ('photos', 'Photography archive', 'Media', 'https://commons.wikimedia.org/'),
             ('fieldbook', 'Field notes', 'Research', 'https://www.gutenberg.org/')]
    if phase == 'install':
        for i, (slug, title, tag, url) in enumerate(links):
            resp = api.post(endpoint, headers=headers,
                            data=dict(longUrl=url, customSlug=slug, title=title, tags=[tag]))
            assert resp.ok, ('create', resp.status)
            short = resp.json()['shortUrl']
            assert short == origin + '/s/' + slug, 'Unexpected short URL'
            for _ in range(i + 1):
                redirect = api.get(short, max_redirects=0)
                assert redirect.status in (301, 302, 307, 308) and redirect.headers['location'] == url
    listing = api.get(endpoint, headers=headers)
    assert listing.ok and len(listing.json()['shortUrls']['data']) == len(links)
    page.goto('/')
    page.locator('.servers-list__server-item').filter(has_text='My links').click()
    expect(page.locator('body')).to_contain_text('Short URLs', ignore_case=True)
