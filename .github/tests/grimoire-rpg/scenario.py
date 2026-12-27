"""Exercise administrator setup, campaign creation and persistent initialization."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    assert api.get('/api/health').json()['status'] == 'ok'
    if phase == 'install':
        assert api.get('/api/auth/status').json()['initialized'] is False
        password = secrets.token_hex(18) + '!T7'
        page.locator('#setup-username').fill('Storyteller')
        page.locator('#setup-password').fill(password)
        page.locator('#setup-confirm').fill(password)
        with page.expect_response('**/api/auth/setup') as response:
            page.locator('#setup-confirm').press('Enter')
        assert response.value.ok
        headers = {'Authorization': 'Bearer ' + response.value.json()['token']}
        name = 'Lanterns of the Hollow'
        campaign = api.post('/api/campaigns', headers=headers, data={'name': name, 'is_gm_campaign': True})
        assert campaign.status == 201
        detail = api.get('/api/campaigns/' + str(campaign.json()['id']), headers=headers)
        assert detail.json()['name'] == name
    else:
        expect(page.locator('#login-username')).to_be_visible()
    assert api.get('/api/auth/status').json()['initialized'] is True
