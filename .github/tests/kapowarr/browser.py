"""Use the Umbrel gateway to exercise Kapowarr without external accounts or downloads."""
from hashlib import sha256
from pathlib import Path
import platform
import secrets
import sys
import time
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

host, phase, fixture = sys.argv[1:]
base = 'https://' + host
origin = base + ':13039'
fingerprint = Path(fixture, 'fingerprint')
expect.set_options(timeout=30000)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin)
    client = ctx.request
    for path in ('/', '/api/public', '/api/volumes', '/api/socket.io/?EIO=4&transport=polling'):
        status = client.get(path, max_redirects=0).status
        assert status in (302, 303, 307, 308, 401, 403), (path, status)
    assert client.post(base + '/trpc/user.login', data={'password': sys.stdin.read()},
                       headers={'Origin': base}).ok
    assert client.get('/api/volumes').status == 401
    page = ctx.new_page()
    errors = []
    foreign = []
    page.on('pageerror', lambda e: errors.append(e.name))
    page.on('request', lambda r: foreign.append(urlsplit(r.url).hostname)
            if r.url.startswith('http') and urlsplit(r.url).hostname != host else None)
    page.goto('/')
    assert page.evaluate('window.isSecureContext')
    expect(page.locator('#empty-library')).to_be_visible()
    page.wait_for_function('typeof socket !== "undefined" && socket.connected')
    print('Umbrel authentication and first-load Socket.IO connection passed')
    key = page.evaluate("usingApiKey()")
    assert key and len(key) >= 24
    assert page.evaluate('''token => !JSON.stringify([localStorage, sessionStorage]).includes(token)
                            && sessionStorage.length === 0''', key)
    params = {'api_key': key}

    def query(path):
        response = client.get('/api/' + path, params=params)
        assert response.ok, (path, response.status)
        return response.json()['result']

    about = query('system/about')
    assert about['version'].lower().lstrip('v') == '1.3.2'
    assert about['runs_64bit'] == (platform.machine() == 'x86_64')
    assert about['database_location'] == '/app/db/Kapowarr.db'
    assert query('settings')['download_folder'].rstrip('/') == '/app/temp_downloads'
    assert query('settings')['db_backup_folder'].rstrip('/') == '/app/db'
    assert [r['folder'] for r in query('rootfolder')] == ['/comics/']
    page.goto('/settings/mediamanagement')
    expect(page.locator('#root-folder-list input')).to_have_value('/comics/')
    page.goto('/settings/general')
    expect(page.locator('#cv-input')).to_be_visible()
    page.goto('/system/tasks')
    backup = page.locator('#task-intervals [data-task_name="backup_db"]')
    expect(backup).to_be_visible()
    if phase == 'install':
        fingerprint.write_text(sha256(key.encode()).hexdigest())
        backup.get_by_title('Edit the schedule').click()
        page.locator('#task-schedule-preset').select_option('0 0 * * *')
        page.locator('#task-submit').click()
        expect(backup.locator('.schedule-column')).to_have_text('Once per day')
        backup.get_by_title('Run the task').click()
        for _ in range(50):
            if query('system/database/backups'):
                break
            time.sleep(0.25)
    else:
        assert fingerprint.read_text() == sha256(key.encode()).hexdigest()
    expect(backup.locator('.schedule-column')).to_have_text('Once per day')
    assert query('system/database/backups')
    page.goto('/system/backups')
    expect(page.locator('#backup-list tr').first).to_contain_text('Kapowarr_')
    if phase == 'restart':
        # The optional app password uses an encrypted tab session. Test a new
        # login, key rotation and two page changes without persistent secrets.
        password = secrets.token_urlsafe(24)
        assert client.put('/api/settings', params=params, data={'auth_password': password}).ok
        page.goto('/system/tasks')
        expect(page.locator('#password-input')).to_be_visible()
        page.locator('#password-input').fill(password)
        page.locator('#login-form button').click()
        expect(backup).to_be_visible()
        page.goto('/settings/general')
        page.wait_for_function("document.querySelector('#api-input').value.length >= 24")
        with page.expect_navigation():
            page.locator('#generate-api').click()
        page.wait_for_function('typeof socket !== "undefined" && socket.connected')
        rotated = page.evaluate('usingApiKey()')
        assert rotated and rotated != key
        page.goto('/system/tasks')
        expect(backup).to_be_visible()
        assert page.evaluate("""values => {
            const storage = JSON.stringify([localStorage, sessionStorage]);
            return values.every(value => !storage.includes(value));
        }""", [password, key, rotated])
        print('Optional password and key rotation passed')
    assert not errors, errors
    assert not foreign, foreign
    print('Library, metadata settings, task schedule and database backup passed after', phase)
    browser.close()
