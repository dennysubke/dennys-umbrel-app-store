import re
import sys
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    assert version == '0.9.1'
    origin = page.evaluate('location.origin')
    api = page.context.request
    prefix = origin + '/api/v1/'
    expect(page.locator('input[autocomplete=username]:visible')).to_be_visible()
    assert api.get(prefix+'invoices', max_redirects=0).status == 401
    page.locator('input[autocomplete=username]:visible').fill('admin')
    page.locator('input[type=password]:visible').fill(sys.stdin.readline().strip())
    with page.expect_response(lambda r: r.url == prefix+'auth/login' and r.request.method=='POST') as logged:
        page.get_by_role('button', name='Sign in', exact=True).click()
    assert logged.value.ok
    expect(page.locator('input[type=password]:visible')).to_have_count(0)
    assert any(c['name']=='session' and c['secure'] and c['httpOnly'] for c in page.context.cookies(origin))

    def call(method, path, body=None):
        r = api.fetch(prefix+path, method=method, headers={'Origin': origin}, data=body, max_redirects=0)
        assert r.ok, (method, path, r.status)
        return r.json()['data']

    assert call('GET', 'auth/me')
    ref = fixture / 'draft-id'
    name = 'Poppy Hill Books'
    line = 'Letterpress invitations'
    if phase == 'install':
        call('PUT', 'settings', dict(company_name='Copper Finch Press', onboarding_completed='true', company_country='US'))
        customer = call('POST', 'customers', dict(name=name, country='US'))
        draft = call('POST', 'invoices', dict(customer_id=customer['id'], issue_date='2026-12-01',
                    items=[dict(description=line, quantity=100, unit_price=4)]))
        ref.write_text(str(draft['id']))
    key = ref.read_text()
    assert re.fullmatch(r'[A-Za-z0-9_-]+', key)
    path = 'invoices/'+key
    saved = call('GET', path)
    assert str(saved['id']) == key and saved['status']=='draft'
    assert saved['items'][0]['description']==line and saved['items'][0]['quantity']==100
    preview = api.get(prefix+path+'/preview', max_redirects=0)
    assert preview.ok and line in preview.text() and name in preview.text()
    page.goto(origin+'/invoices/all')
    expect(page.locator('body')).to_contain_text(name)
    print(phase, 'authenticated invoice, customer, HTML export and secure session verified')
