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
    reject = page.get_by_role('button', name=re.compile('reject', re.I))
    page.add_locator_handler(reject, lambda: reject.click())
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
