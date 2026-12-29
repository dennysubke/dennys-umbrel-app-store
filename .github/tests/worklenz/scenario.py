import re
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    from urllib.parse import urlsplit
    host = urlsplit(page.url).netloc
    page.context.route('**/*', lambda r: r.continue_() if urlsplit(r.request.url).netloc == host else r.abort())
    project = 'Field Guide Launch'
    key = fixture / 'workspace'
    first = phase == 'install'
    if first:
        key.write_text(secrets.token_hex(14) + 'Az7!')
        key.chmod(0o600)
    form = 'signup' if first else 'login'
    def report(response):
        route = urlsplit(response.url).path
        if route in ('/secure/signup', '/secure/login', '/secure/verify', '/csrf-token'):
            print('Stage', route.split('/')[-1].split('-')[0], response.status)
    page.on('response', report)
    page.on('pageerror', lambda error: print('Stage JS', type(error).__name__))
    page.on('framenavigated', lambda f: print('Stage route', urlsplit(f.url).path.split('/')[1:2] if urlsplit(f.url).path.startswith(('/auth/', '/worklenz/')) else 'other'))
    page.goto('/auth/' + form)
    assert page.evaluate('window.VITE_API_URL === location.origin')
    if first:
        page.fill('#signup_name', 'Alex Morgan')
    page.fill('#' + form + '_email', 'alex@example.org')
    page.locator('form input[type=password]:visible').fill(key.read_text())
    page.locator('#' + form + ' button[type=submit]').click()
    if first:
        page.wait_for_timeout(1800)
        content = page.locator('body').inner_text().lower()
        print('Stage notices', [s for s in ('required','invalid','failed','recaptcha','blocked','provider','successfully','server error','not allowed','strong password','too many','forbidden') if s in content])
        page.wait_for_url('**/worklenz/setup**')
        field = page.locator('input:visible').first
        field.fill('Northwind Studio')
        field.press('Enter')
        expect(field).not_to_have_value('Northwind Studio')
        def seed(route):
            import json
            req = route.request
            assert urlsplit(req.url).netloc == host and req.method == 'POST'
            data = req.post_data_json
            assert data['project_name'] == project
            data['tasks'] = ['Select cover photography', 'Review the coastal trail map', 'Proofread species notes', 'Check the print sample', 'Prepare the launch newsletter', 'Schedule the bookstore event']
            route.continue_(post_data=json.dumps(data))
        page.route('**/settings/setup', seed)
        field.fill(project)
        field.press('Enter')
        page.get_by_role('button', name=re.compile('skip', re.I)).click()
        page.wait_for_url('**/worklenz/projects/**')
    else:
        page.wait_for_url('**/worklenz/**')
        page.goto('/worklenz/projects')
    expect(page.get_by_text(project, exact=True).first).to_be_visible()
    assert '/worklenz/' in page.url
    if first:
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1500, 'height': 740})
        project_url = page.url.split('?')[0]
        for idx, url in enumerate([page.url, project_url + '?tab=board&pinned_tab=board', '/worklenz/home'], 1):
            page.goto(url)
            page.wait_for_timeout(4200)
            assert '/worklenz/' in page.url and not page.locator('input[type=password]').count()
            page.screenshot(path=path / f'{idx}.png', animations='disabled')
