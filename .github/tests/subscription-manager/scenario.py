"""Save a monthly bill, verify SQLite persistence through API and UI."""
from datetime import date
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = 'https://' + urlsplit(page.url).netloc + '/api/'
    expect(page.get_by_role('heading', name='Subscription Manager', exact=True)).to_be_visible()
    name = 'Studio membership'
    assert page.request.get(api + 'init').ok
    if phase == 'install':
        item = dict(name=name, amount=14.75, dueDate=date.today().isoformat(),
                    icon='home', color='#32c5b8', account='Personal', autopay=True,
                    intervalValue=1, intervalUnit='months', notify=False,
                    currency='USD', endDate=None, tags=['Fitness'])
        r = page.request.post(api + 'subscriptions', data=item)
        assert r.ok, r.status
    saved = page.request.get(api + 'subscriptions').json()
    assert any(i['name'] == name and i['amount'] == 14.75 and i['tags'] == ['Fitness'] for i in saved)
    page.reload()
    expect(page.get_by_text(name, exact=True).first).to_be_visible()
