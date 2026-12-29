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
        if route in ('/secure/signup', '/secure/login', '/secure/verify', '/csrf-token', '/api/v1/settings/setup'):
            print('Stage', route.split('/')[-1].split('-')[0], response.status)
    page.on('response', report)
    page.on('pageerror', lambda error: print('Stage JS', type(error).__name__))
    page.on('framenavigated', lambda f: print('Stage route', urlsplit(f.url).path.split('/')[1:2] if urlsplit(f.url).path.startswith(('/auth/', '/worklenz/')) else 'other'))
    page.goto('/auth/' + form)
    assert page.evaluate('window.VITE_API_URL === location.origin')
    if first:
        page.fill('#signup_name', 'Alex Morgan')
    page.fill('#' + form + '_email', 'alex@example.org')
    if not first:
        page.locator('#login_email').press('Enter')
    page.locator('form input[type=password]:visible').fill(key.read_text())
    page.locator('#' + form + ' button[type=submit]').click()
    if first:
        page.wait_for_timeout(1800)
        content = page.locator('body').inner_text().lower()
        print('Stage notices', [s for s in ('required','invalid','failed','recaptcha','blocked','provider','successfully','server error','not allowed','strong password','too many','forbidden') if s in content])
        page.wait_for_url('**/worklenz/setup**')
        expect(page.locator('input:visible').first).to_be_visible()
        task_names = ['Select cover photography', 'Review the coastal trail map', 'Proofread species notes', 'Check the print sample', 'Prepare the launch newsletter', 'Schedule the bookstore event']
        project_id = page.evaluate("""async data => {
            const csrf = await (await fetch('/csrf-token')).json();
            const response = await fetch('/api/v1/settings/setup', {
                method: 'POST', headers: {'Content-Type':'application/json', 'X-CSRF-Token':csrf.token},
                body: JSON.stringify(data)
            });
            const result = await response.json();
            return result.done ? result.body.id : null;
        }""", dict(team_name='Northwind Studio', project_name=project, team_members=[], tasks=task_names))
        assert project_id and re.fullmatch('[a-f0-9-]{36}', project_id)
        page.goto('/worklenz/projects/' + project_id + '?tab=tasks-list&pinned_tab=tasks-list')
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
        def settle(url):
            page.goto(url)
            page.wait_for_timeout(3400)
            reject = page.get_by_role('button', name=re.compile('reject', re.I))
            if reject.count():
                reject.first.click()
                page.wait_for_timeout(800)
            expect(page.get_by_text('We use cookies', exact=True)).not_to_be_visible()
        board_url = project_url + '?tab=board&pinned_tab=board'
        list_url = page.url
        settle(board_url)
        for task, group in zip(task_names[:4], ['Doing', 'Done', 'Doing', 'Done']):
            item = page.get_by_text(task, exact=True).first
            header = page.get_by_text(re.compile('^' + group + r'\s*\(')).first
            if item.is_visible() and header.is_visible():
                src, dst = item.bounding_box(), header.bounding_box()
                page.mouse.move(src['x'] + 10, src['y'] + 8)
                page.mouse.down()
                page.mouse.move(src['x'] + 28, src['y'] + 8, steps=6)
                page.wait_for_timeout(250)
                page.mouse.move(dst['x'] + 50, dst['y'] + 85, steps=24)
                page.wait_for_timeout(360)
                page.mouse.up()
                page.wait_for_timeout(900)
        for idx, url in enumerate([list_url, board_url, '/worklenz/home'], 1):
            settle(url)
            assert '/worklenz/' in page.url and not page.locator('input[type=password]').count()
            page.screenshot(path=path / f'{idx}.png', animations='disabled')
