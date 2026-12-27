"""Register a diary and read its saved entry after restart."""
import os
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = 'https://' + urlsplit(page.url).netloc + '/api/'
    expect(page.locator('#loginUsername')).to_be_visible()
    status = page.request.get(api + 'users/isRegistrationAllowed').json()
    assert status['registration_allowed'] == (phase == 'install')
    account = dict(username='journaltest', password=os.environ['DIARY_TEST_PASSWORD'])
    if phase == 'install':
        r = page.request.post(api + 'users/register', data=account)
        assert r.ok and r.json()['success'], r.status
    page.locator('#loginUsername').fill(account['username'])
    page.locator('#loginPassword').fill(account['password'])
    page.locator('#loginPassword').press('Enter')
    page.wait_for_url('**/write**')
    day = dict(day=11, month=3, year=2025)
    text = 'The first tulips opened today.'
    if phase == 'install':
        r = page.request.post(api + 'logs/saveLog', data=dict(**day, text=text, date_written='3/11/2025, 10:35 AM'))
        assert r.ok, r.status
    r = page.request.get(api + 'logs/getLog', params=day)
    assert r.ok and r.json()['text'] == text, r.status
