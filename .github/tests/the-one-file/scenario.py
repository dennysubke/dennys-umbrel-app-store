"""Exercise the local Verse admin account and a private persistent room."""
import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    headers = {'Origin': page.evaluate('location.origin')}
    assert api.get('/api/health').ok
    assert api.get('/api/admin/rooms').status == 401
    page.goto('/admin/login')
    expect(page.locator('input[type=password]').first).to_be_visible()
    r = api.post('/api/admin/login', headers=headers, data={
        'email': 'admin@umbrel.local', 'password': os.environ.pop('VERSE_TEST_PASS')})
    assert r.ok and r.json()['success']
    if phase == 'install':
        headers['x-csrf-token'] = api.get('/api/auth/csrf').json()['token']
        room = api.post('/api/admin/rooms', headers=headers,
                        data={'destructMode': 'never', 'allowGuests': False})
        assert room.ok and not room.json()['allowGuests']
        (fixture / 'room').write_text(room.json()['id'])
    rid = (fixture / 'room').read_text()
    assert any(r['id'] == rid for r in api.get('/api/admin/rooms').json()['rooms'])
    page.goto('/admin')
    expect(page.locator('body')).to_contain_text('Rooms')
