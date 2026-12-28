"""Exercise client provisioning and token-only agent access on a fresh instance."""
import os
import re
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    root = 'https://' + urlsplit(page.url).netloc
    page.goto('/login')
    page.locator('#username').fill('admin')
    page.locator('#password').fill(os.environ['BBS_TEST_PASSWORD'])
    page.locator('form button[type=submit]').first.click()
    page.wait_for_url(lambda url: urlsplit(url).path in ('/', '/dashboard'))
    if phase == 'install':
        page.goto('/clients/add')
        form = page.locator('form[action="/clients/add"]')
        form.locator('input[name=name]').fill('Observatory')
        form.locator('button[type=submit]').click()
        page.wait_for_url(re.compile(r'/clients/[0-9]+[?]tab=install'))
    page.goto('/clients')
    expect(page.get_by_text('Observatory', exact=True).first).to_be_visible()
    page.goto('/clients/1?tab=install')
    command = page.locator('#installCmdLinux').text_content()
    key = command.split('--key ')[-1].strip()
    if not re.fullmatch('[a-f0-9]{64}', key):
        raise RuntimeError('No enrollment key for the new test client')
    ctx = page.context.browser.new_context(base_url=root)
    remote = ctx.request
    for path in ('/dashboard', '/api/agent/download?file=install.sh', '/clients'):
        assert remote.get(path, max_redirects=0).status in (301, 302, 303, 307, 308)
    for path in ('tasks', 'ssh-key'):
        assert remote.get('/api/agent/' + path, max_redirects=0).status == 401
    for path in ('register', 'status', 'heartbeat', 'info', 'progress', 'catalog'):
        assert remote.post('/api/agent/' + path, data={}, max_redirects=0).status == 401
    auth = {'Authorization': 'Bearer ' + key}
    response = remote.post('/api/agent/register', headers=auth, data={'hostname': 'observatory'})
    assert response.ok
    result = response.json()
    assert result['status'] == 'ok' and result['ssh_port'] == 6717 and result['ssh_unix_user']
    assert remote.get('/api/agent/tasks', headers=auth).ok
    ctx.close()
