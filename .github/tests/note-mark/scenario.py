"""Exercise first signup, Markdown storage and account persistence."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    info = api.get('/api/info').json()
    assert info['allowInternalSignup'] and info['allowInternalLogin']
    expect(page.get_by_role('link', name='Login', exact=True).first).to_be_visible()
    if phase == 'install':
        user = {'username': 'rivers', 'password': secrets.token_hex(18)}
        assert api.post('/api/users', data={**user, 'name': 'Alex Rivers'}).status == 201
        assert api.post('/api/auth/s/start', data={**user, 'grant_type': 'password'}).status == 204
        note = '/api/tree/content/u/rivers/Journal'
        text = '# Journal\n\nFollow the creek to the old stone bridge.'
        assert api.put(note, data=text, headers={'Content-Type': 'text/markdown'}).ok
        assert 'old stone bridge' in api.get(note).text()
        page.goto('/rivers/Journal')
        expect(page.get_by_text('Follow the creek', exact=False).first).to_be_visible()
    profile = api.get('/api/users/rivers')
    assert profile.ok and 'rivers' in profile.text()
