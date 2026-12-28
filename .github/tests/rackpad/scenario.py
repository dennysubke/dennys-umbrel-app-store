"""Persist a manual rack inventory in an isolated installation."""
import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    fresh = phase == 'install'
    assert api.get('/api/auth/status').json()['needsBootstrap'] == fresh
    expect(page.get_by_role('button', name='Create admin account' if fresh else 'Sign in', exact=True)).to_be_visible()
    headers = {'Origin': page.evaluate('location.origin')}
    user = {'username': 'archivist', 'password': os.environ.pop('RACK_TEST_PASS')}
    if fresh:
        assert api.post('/api/auth/bootstrap', headers=headers, data={**user, 'loadDemoData': False}).status == 201
    login = api.post('/api/auth/login', headers=headers, data=user)
    assert login.status == 200
    headers['Authorization'] = 'Bearer ' + login.json()['token']
    assert api.get('/api/auth/me', headers=headers).json()['user']['username'] == 'archivist'
    def create(kind, data):
        result = api.post('/api/' + kind, headers=headers, data=data)
        assert result.status == 201, result.status
        return result.json()['id']
    if fresh:
        lab = create('labs', {'name': 'Workshop'})
        room = create('rooms', {'name': 'Studio', 'labId': lab})
        rack = create('racks', {'labId': lab, 'roomId': room, 'name': 'Studio rack', 'totalU': 12})
        (fixture / 'rack').write_text(str(rack))
    rack = (fixture / 'rack').read_text()
    result = api.get('/api/racks/' + rack, headers=headers).json()
    assert result['name'] == 'Studio rack' and result['totalU'] == 12
