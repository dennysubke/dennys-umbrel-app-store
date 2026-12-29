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
    if phase == 'install':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1350, 'height': 645})
        page.wait_for_timeout(2200)
        urls = page.locator('a[href*="/server/"]').evaluate_all('(xs) => xs.map(x=>x.href)')
        import re
        views = [page.url] + [url for url in dict.fromkeys(urls) if url.startswith(origin + '/server/')
                              and re.search(r'/(short-urls|tags|visits|overview|list-short-urls|create-short-url|domains|short-urls/create)/?$', url)]
        for n, url in enumerate(views[:8], 1):
            page.goto(url)
            page.wait_for_timeout(2400)
            if page.locator('input[type=password]:visible').count() == 0:
                page.screenshot(path=path / f'{n}.png', animations='disabled')
