import re
from pathlib import Path
from playwright.sync_api import expect

def verify(page,phase,fixture,version):
    assert version=='0.8.4'
    search=page.get_by_placeholder('Search Games')
    try:
        expect(search).to_be_visible()
        assert page.url.split('?',1)[0].split('/')[3]=='web'
        req=page.context.request
        cors=req.get('/web/',headers={'Origin':'https://example.invalid'})
        assert cors.ok and 'access-control-allow-origin' not in cors.headers
        if phase=='install':
            page.get_by_text('update your library',exact=True).click()
            dlg=page.get_by_role('dialog',name='Update Library')
            dlg.get_by_role('button',name='Update',exact=True).click()
            expect(dlg).to_be_hidden()
        platform=page.locator('button[aria-expanded]').filter(has_text='Arcade').first
        expect(platform).to_be_visible(timeout=60000)
        if platform.get_attribute('aria-expanded')=='false': platform.click()
        games=page.locator('aside a[href*="/games/"]:visible')
        title=games.filter(has_text='Polar Drift').first
        expect(title).to_be_visible()
        other=games.filter(has_text='Signal Hill').first
        expect(other).to_be_visible()
        search.fill('Polar')
        expect(other).to_be_hidden()
        expect(title).to_be_visible()
        title.click()
        page.wait_for_url(re.compile('/games/[0-9]+'))
        expect(page.get_by_text('Polar Drift',exact=True).first).to_be_visible()
    except Exception:
        print(phase,'search visible:',search.is_visible(),'dialogs:',page.get_by_role('dialog').count())
        if search.is_visible():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,pre,code')],timeout=4000)
        raise
