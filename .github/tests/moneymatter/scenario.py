import sys
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    password = sys.stdin.readline().strip()
    assert len(password) >= 32 and version == '0.37.2'
    origin = page.evaluate('location.origin')
    api = page.request
    url = origin + '/api/v1/'
    credentials = dict(email='reader@example.com', password=password)

    def post(path, payload):
        reply = api.post(url + path, data=payload, headers={'Origin': origin}, max_redirects=0)
        print(path, reply.status)
        return reply

    assert api.get(url + 'accounts', max_redirects=0).status in (401, 403)
    if phase == 'install':
        assert post('auth/sign-up/email', dict(name='River', **credentials)).ok
    assert post('auth/sign-in/email', credentials).ok
    assert any('denny_moneymatter' in c['name'] and c['secure'] and c['httpOnly'] for c in page.context.cookies(origin))
    assert api.get(url + 'auth/signups-open').json()['response']['signupsOpen'] is False
    if phase == 'install':
        assert post('auth/sign-up/email', dict(name='Second', email='second@example.com', password=password)).status == 403
        assert post('user/settings/onboarding/setup', dict(answers=dict(goals=[], holdings=[], tagSets=[]))).ok
        assert post('user/currencies/base', dict(currencyCode='USD')).ok
        assert post('accounts', dict(name='Trail fund', accountCategory='saving', initialBalance=1450, currencyCode='USD', type='system')).ok
    ledger = api.get(url + 'accounts')
    assert ledger.ok and 'Trail fund' in ledger.text()
    page.goto(origin + '/accounts', wait_until='domcontentloaded')
    expect(page.get_by_text('Trail fund', exact=True).first).to_be_visible()
    expect(page.get_by_text('$1,450.00', exact=True).first).to_be_visible()
