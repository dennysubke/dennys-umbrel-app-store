import os
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/', wait_until='domcontentloaded')
    key = fixture / '.local-test'
    if phase == 'install':
        with os.fdopen(os.open(key, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as stream:
            stream.write(secrets.token_urlsafe(27))
        page.locator('#LocalStrategyUsername').fill('Studio')
        page.locator('#LocalStrategyPassword').fill(key.read_text())
        page.locator('input[type=submit][value=Save]').click()
    page.locator('#username').fill('Studio')
    page.locator('#password').fill(key.read_text())
    page.locator('button[value=Login]').click()
    dashboard = page.locator('.dashboard[x-uid]')
    expect(dashboard).to_be_visible(timeout=25000)
    expect(dashboard).to_contain_text('FileFlows')
    uid = dashboard.get_attribute('x-uid')
    record = fixture / 'board-id'
    if phase == 'install':
        record.write_text(uid)
    else:
        assert uid == record.read_text()
        key.unlink()
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1330, 'height': 637})

        def shoot(n):
            page.wait_for_timeout(850)
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        page.wait_for_timeout(1600)
        shoot(1)
        page.goto('/settings/dashboards/' + uid)
        page.wait_for_timeout(2200)
        shoot(2)
        page.goto('/settings/system/search-engines')
        page.wait_for_timeout(2200)
        shoot(3)
