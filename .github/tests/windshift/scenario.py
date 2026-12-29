import secrets
from urllib.parse import urlsplit


def verify(page, phase, fixture, version):
    origin = 'https://' + urlsplit(page.url).netloc
    key = fixture / 'password'
    item = fixture / 'item'
    title = 'Plan the island survey'
    def request(path, data=None):
        res = page.evaluate("""async ([path, data]) => {
            const response = await fetch(path, data ? {
              method:'POST', headers:{'Content-Type':'application/json'},
              body:JSON.stringify(data)
            } : {});
            if (!response.ok) return [response.status, null];
            const result = await response.json();
            return [response.status, result.data || result];
        }""", [path, data])
        assert 200 <= res[0] < 300, (path, res[0])
        return res[1]
    assert page.evaluate('location.origin') == origin
    status = request('/api/setup/status')
    if phase == 'install':
        assert not status['setup_completed']
        key.write_text(secrets.token_hex(14) + 'Az7!')
        key.chmod(0o600)
        request('/api/setup/complete', dict(admin_user=dict(email='alex@example.org', username='alex', first_name='Alex', last_name='Morgan', password=key.read_text()), module_settings=dict(time_tracking_enabled=True, test_management_enabled=True)))
        workspace = request('/api/workspaces/personal')
        created = request('/api/v2/items', dict(workspace_id=workspace['id'], title=title, description='Check the tides', is_task=True))
        item.write_text(str(int(created['id'])))
    else:
        assert status['setup_completed']
        request('/api/auth/login', dict(email_or_username='alex', password=key.read_text()))
    assert request('/api/v2/items/' + item.read_text())['title'] == title
