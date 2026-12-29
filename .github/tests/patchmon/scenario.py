import os
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/', wait_until='domcontentloaded')
    key = fixture / '.local-test'
    if phase == 'install':
        with os.fdopen(os.open(key, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as stream:
            stream.write(secrets.token_urlsafe(21) + '8!Az')
        for field, value in [('firstName', 'Robin'), ('lastName', 'Hill'), ('username', 'robin'),
                             ('email', 'robin@example.invalid'), ('password', key.read_text()),
                             ('confirmPassword', key.read_text())]:
            page.locator(f'input[name={field}]').fill(value)
        forward = page.get_by_role('button', name='Next', exact=True)
        forward.click()
        page.get_by_role('button', name='Skip (').click()
        forward.click()
        if forward.is_visible():
            forward.click()
        page.get_by_role('button', name='Access Dashboard').click()
    else:
        page.locator('input[name=username]').fill('robin')
        page.locator('input[name=password]').fill(key.read_text())
        page.locator('button[type=submit]:visible').first.click()
    expect(page.get_by_role('button', name='Collapse sidebar').first).to_be_visible(timeout=30000)
    page.add_locator_handler(page.get_by_role('heading', name="What's New", exact=True),
                             lambda: page.get_by_role('button', name='Close', exact=True).last.click())
    guest = page.context.browser.new_context(base_url=page.evaluate('location.origin'))
    try:
        api = guest.request
        for endpoint in ['hosts/install', 'settings/update-interval', 'patching/runs/active']:
            assert api.get('/api/v1/' + endpoint, max_redirects=0).status == 401, endpoint
        for endpoint in ['output', 'items']:
            assert api.post('/api/v1/patching/runs/1/' + endpoint, max_redirects=0).status == 401, endpoint
    finally:
        guest.close()
    page.goto('/settings/host-groups')
    if phase == 'install':
        for group, desc, color in [('Canary', 'First wave for package validation', '#10B981'),
                                   ('Studio', 'Workstations and rendering nodes', '#8B5CF6'),
                                   ('Storage', 'Weekend maintenance window', '#F59E0B')]:
            page.get_by_title('Create host group').click()
            page.get_by_placeholder('e.g., Production Servers').fill(group)
            page.get_by_placeholder('Optional description for this group').fill(desc)
            page.get_by_placeholder('#3B82F6').fill(color)
            page.locator('button[type=submit]').filter(has_text='Create Group').click()
            expect(page.get_by_role('cell', name=group, exact=True)).to_be_visible()
    expect(page.get_by_role('cell', name='Storage', exact=True)).to_be_visible()
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1330, 'height': 637})

        def shoot(n):
            page.mouse.move(0, 0)
            page.wait_for_timeout(850)
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        shoot(1)
        page.goto('/automation')
        expect(page.get_by_text('Scheduled Tasks', exact=True).first).to_be_visible()
        page.wait_for_timeout(1600)
        shoot(2)
        page.goto('/settings/agent-config')
        page.wait_for_timeout(1600)
        shoot(3)
