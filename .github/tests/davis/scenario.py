import base64
import os
import secrets


def verify(page, phase, fixture, version):
    page.goto('/dashboard')
    page.fill('#inputUsername', 'admin')
    page.fill('#inputPassword', os.environ.pop('DAV_ADMIN'))
    page.press('#inputPassword', 'Enter')
    page.wait_for_url('**/dashboard')
    key = fixture / 'dav-test'
    if phase == 'install':
        key.write_text(secrets.token_hex(18))
        page.goto('/users/new')
        for field, value in [('username', 'studio'), ('displayName', 'Studio North'), ('email', 'studio@example.org'), ('password_first', key.read_text()), ('password_second', key.read_text())]:
            page.fill('#user_' + field, value)
        page.click('#user_save')
        page.wait_for_url('**/users/')
    page.goto('/users/')
    page.locator('a[href="mailto:studio@example.org"]').first.wait_for()
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size(dict(width=1350, height=670))
        def shot(n):
            page.wait_for_timeout(650)
            page.screenshot(path=path / f'{n}.png')
        for uid, name in [('mira','Mira West'),('kai','Kai Palmer'),('june','June Parker')]:
            page.goto('/users/new')
            pwd = secrets.token_hex(18)
            for field,value in [('username',uid),('displayName',name),('email',uid+'@example.org'),('password_first',pwd),('password_second',pwd)]:
                page.fill('#user_'+field,value)
            page.click('#user_save')
            page.wait_for_url('**/users/')
        shot(1)
        for uri,name,description,color in [('studio-hours','Studio Hours','Open sessions and team workshops','#15997C'),('exhibitions','Exhibitions','Opening nights and artist visits','#7952C9'),('production','Production','Print deadlines and deliveries','#EE7133')]:
            page.goto('/calendars/1/new')
            for field,value in [('uri',uri),('displayName',name),('description',description),('calendarColor',color)]:
                page.fill('#calendar_instance_'+field,value)
            page.check('#calendar_instance_events')
            page.click('#calendar_instance_save')
            page.wait_for_url('**/calendars/1')
        shot(2)
        page.locator('.list-group-item').filter(has_text='Studio Hours').first.locator('.share-modal:visible').first.click()
        page.locator('#shareModal').wait_for()
        shot(3)
        page.goto('/users/')
    api = page.context.browser.new_context(base_url=page.url.split('/users/')[0]).request
    endpoint = '/dav/calendars/studio/default/'
    challenge = api.fetch(endpoint, method='PROPFIND', headers={'Depth': '0'}, max_redirects=0)
    assert challenge.status == 401, challenge.status
    auth = base64.b64encode(('studio:' + key.read_text()).encode()).decode()
    response = api.fetch(endpoint, method='PROPFIND', headers={'Depth': '0', 'Authorization': 'Basic ' + auth})
    assert response.status == 207 and 'multistatus' in response.text()
