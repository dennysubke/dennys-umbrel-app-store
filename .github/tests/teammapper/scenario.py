import time
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID
from playwright.sync_api import expect


def verify(p, phase, fixture, version):
    step = 'new map'
    try:
        marker = fixture / 'map-id'
        title = 'Radio studio'
        if phase == 'install':
            p.get_by_text('Create mind map',exact=True).click()
            expect(p.get_by_text('Root node',exact=True)).to_be_visible()
            expect(p.locator('#add-tree-button')).to_be_enabled()
            url = urlsplit(p.url)
            assert url.fragment
            map_id = str(UUID(url.path.rstrip('/').split('/')[-1]))
            marker.write_text(map_id)
            step = 'second editor'
            other = p.context.browser.new_context(locale='en-US')
            other.add_cookies(p.context.cookies())
            editor = other.new_page()
            editor.goto(p.url, wait_until='domcontentloaded')
            expect(editor.get_by_text('Root node',exact=True)).to_be_visible()
            expect(editor.locator('#add-tree-button')).to_be_enabled()
            step = 'live branch'
            editor.get_by_text('Root node',exact=True).click()
            editor.locator('#floating-add-node').click()
            editor.keyboard.type(title)
            editor.locator('.map').click()
            expect(p.get_by_text(title,exact=True)).to_be_visible()
        step = 'server persistence without edit authority'
        map_id = str(UUID(marker.read_text()))
        deadline = time.monotonic() + 60
        while True:
            r = p.request.get('/api/maps/' + map_id)
            if r.ok and title in r.text():
                assert r.json()['writable'] is False
                break
            assert time.monotonic() < deadline
            time.sleep(0.5)
        if phase == 'install':
            other.close()
        else:
            step = 'reopen after restart'
            p.goto('/map/' + map_id, wait_until='domcontentloaded')
            expect(p.get_by_text(title,exact=True)).to_be_visible()
            expect(p.locator('#add-tree-button')).to_be_disabled()
        print(phase, 'verified server map and read-only access')
    except Exception as exc:
        print(phase, step, type(exc).__name__, 'failed at', exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png', mask=[p.locator('input,textarea,pre,code,canvas,img,[role=alert],mat-dialog-container')])
        raise AssertionError('TeamMapper check failed') from None
