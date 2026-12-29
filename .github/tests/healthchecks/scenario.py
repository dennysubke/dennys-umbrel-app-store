import os
import re
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/accounts/login/')
    page.locator('#login-form input[name=email]').fill('admin@example.invalid')
    page.locator('#login-password').fill(os.environ.pop('INITIAL_LOGIN'))
    page.locator('#login-form button[type=submit]').click()
    page.wait_for_url('**/projects/*/checks/')
    base = page.url
    origin = page.evaluate('location.origin')
    if phase == 'install':
        token = page.locator('input[name=csrfmiddlewaretoken]').first.input_value()
        for name, tag, period in [('Archive backup', 'storage', 86400), ('Signal relay', 'network', 300),
                                  ('Nightly snapshots', 'storage', 86400), ('Sensor import', 'telemetry', 3600)]:
            form = dict(name=name, slug=name.lower().replace(' ', '-'), tags=tag, timeout=str(period),
                        kind='simple', tz='UTC', grace='600', csrfmiddlewaretoken=token)
            result = page.request.post(base + 'add/', form=form, headers={'Referer': base, 'Origin': origin}, max_redirects=0)
            assert result.status == 302, result.status
        page.reload()
    expect(page.get_by_text('Signal relay', exact=True).first).to_be_visible()
    codes = list(dict.fromkeys(re.findall(r'/checks/([0-9a-f-]{36})/details/', page.content())))
    assert len(codes) >= 5
    client = page.context.browser.new_context(base_url=origin)
    try:
        assert client.request.get(base, max_redirects=0).status in (301, 302, 303, 307, 308)
        for code in codes:
            response = client.request.get('/ping/' + code, max_redirects=0)
            assert response.status == 200 and response.text() == 'OK'
    finally:
        client.close()
    page.reload()
    expect(page.get_by_text('Archive backup', exact=True).first).to_be_visible()
    if phase == 'restart':
        page.set_viewport_size({'width': 1440, 'height': 704})
        for n, url in enumerate([base, '/checks/' + codes[0] + '/details/', base.replace('/checks/', '/integrations/')], 1):
            page.goto(url, wait_until='networkidle')
            page.screenshot(path=f'shots/{n}.png')
