"""Exercise the editor preset database without contacting any media server."""
import re
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    expect(page).to_have_title(re.compile('Posterizarr', re.I))
    expect(page.locator('#root')).not_to_be_empty()
    api = page.request
    assert api.get('/api/onboarding/status').json()['success'] is True
    url = '/api/collections/presets'
    preset = {'id': '1700000000000', 'name': 'Cinema night', 'thumbnail': None,
              'bgColor': '#122445', 'borderEnabled': True, 'borderWidth': 8,
              'borderColor': '#ffc462', 'textEnabled': True, 'textAlign': 'center'}
    if phase == 'install':
        previous = api.get(url).json()
        assert isinstance(previous, list) and preset not in previous
        result = api.post(url, data=previous + [preset])
        assert result.ok and result.json()['status'] == 'success'
    assert preset in api.get(url).json()
