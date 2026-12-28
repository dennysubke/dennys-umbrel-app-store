import os
import re


def verify(page, phase, fixture, version):
    page.locator('input[id$=".login"]').first.fill('admin', timeout=45000)
    page.locator('input[type=password]').first.fill(os.environ.pop('EDITOR_TEST_PASS'))
    page.locator('form button[type=submit]').first.click()
    page.wait_for_url(re.compile(r'^https://[^/]+/$'), wait_until='commit', timeout=45000)
    response = page.context.request.get('/playlists', max_redirects=0)
    assert response.status == 200, f'Playlist manager returned {response.status}'
    assert 'Playlists' in response.text() and 'wire:snapshot' in response.text()
    page.locator('a[href$="/playlists"]').first.wait_for(state='attached', timeout=30000)
