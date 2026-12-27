"""Verify native ListenBrainz authentication from a clean client without Umbrel cookies."""
import os
import time
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    root = 'https://' + urlsplit(page.url).netloc
    web = '/apis/web/v1'
    lb = root + '/apis/listenbrainz/1'
    expect(page.locator('body')).not_to_be_empty()
    assert api.get(web + '/health').status == 200
    assert api.post(web + '/login', data={'username': 'admin', 'password': os.environ['KOITO_TEST_PASSWORD']}).status == 204
    page.reload()
    track = 'Evening at the Pier'
    if phase == 'install':
        client = page.context.browser.new_context()
        remote = client.request
        assert remote.get(root + web + '/listens', max_redirects=0).status in (301, 302, 303, 307, 308)
        assert remote.get(lb + '/validate-token', max_redirects=0).status == 401
        assert remote.post(lb + '/submit-listens', data={}, max_redirects=0).status == 401
        key = api.post(web + '/user/apikeys', data={'label': 'Local player'})
        assert key.status == 201
        headers = {'Authorization': 'Token ' + key.json()['key']}
        assert remote.get(lb + '/validate-token', headers=headers, max_redirects=0).status == 200
        meta = {'artist_name': 'Riverlight Trio', 'track_name': track, 'release_name': 'Harbor',
                'additional_info': {'duration': 186, 'media_player': 'Local player'}}
        body = {'listen_type': 'single', 'payload': [{'listened_at': int(time.time()) - 60, 'track_metadata': meta}]}
        assert remote.post(lb + '/submit-listens', headers=headers, data=body, max_redirects=0).status == 200
        client.close()
    for _ in range(20):
        response = api.get(web + '/listens?period=all_time')
        if response.ok and track in response.text():
            break
        time.sleep(1)
    else:
        raise AssertionError('Expected listen not found')
