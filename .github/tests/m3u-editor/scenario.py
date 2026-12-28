import os
import re


def verify(page, phase, fixture, version):
    page.locator('input[id$=".login"]').first.fill('admin', timeout=45000)
    page.locator('input[type=password]').first.fill(os.environ.pop('EDITOR_TEST_PASS'))
    page.locator('form button[type=submit]').first.click()
    page.get_by_text(re.compile(r'^Playlists$')).first.wait_for(timeout=45000)
    assert '/login' not in page.url
