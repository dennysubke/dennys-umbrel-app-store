import os


def verify(page, phase, fixture, version):
    page.locator('#url').wait_for(state='visible')
    api = page.context.request
    token = os.environ.pop('FEED_ACCESS')
    url = 'https://github.com/html2rss/html2rss/releases'
    endpoint = '/api/v1/feeds'
    assert api.post(endpoint, data={'url': url}).status == 401
    result = api.post(endpoint, headers={'Authorization': 'Bearer ' + token}, data={'url': url}, timeout=65000)
    assert result.status == 201, result.status
    feed = result.json()['data']['feed']
    assert feed['public_url'].startswith(endpoint + '/')
    reader = page.context.browser.new_context(base_url=page.evaluate('location.origin'))
    try:
        assert reader.request.get('/', max_redirects=0).status in (301,302,303,307,308)
        assert reader.request.post(endpoint + '/preview', data={'url': url}, max_redirects=0).status in (401,403,404)
        try:
            xml = reader.request.get(feed['public_url'], max_redirects=0, timeout=65000)
        except Exception:
            raise AssertionError('Signed subscription request failed') from None
        assert xml.status == 200 and '<item' in xml.text()
    finally:
        reader.close()
