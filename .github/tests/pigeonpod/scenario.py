"""Exercise the local library without fetching third-party media."""
from playwright.sync_api import expect
from xml.etree import ElementTree


def verify(page, phase, fixture, version):
    expect(page).to_have_title('PigeonPod')
    expect(page.get_by_text('All Episodes', exact=True).first).to_be_visible()
    req = page.request
    cfg = '/api/account/system-config'
    data = req.get(cfg).json()['data']
    url = page.evaluate('location.origin')
    if phase == 'install':
        data['baseUrl'] = url
        assert req.post(cfg, data=data).json()['code'] == 200
        assert req.post('/api/account/update-date-format', data={'dateFormat': 'dd/MM/yyyy'}).json()['code'] == 200
        assert req.get('/api/account/generate-api-key').json()['code'] == 200
    assert req.get(cfg).json()['data']['baseUrl'] == url
    user = req.get('/api/auth/status').json()['data']['user']
    assert user['dateFormat'] == 'dd/MM/yyyy'
    assert bool(user['apiKey'])
    feed = req.get('/api/rss/all.xml', params={'apikey': user['apiKey']})
    assert feed.status == 200
    assert ElementTree.fromstring(feed.body()).find('channel/title') is not None
