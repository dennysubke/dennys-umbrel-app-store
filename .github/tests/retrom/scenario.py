import re
from pathlib import Path
from playwright.sync_api import expect

def verify(page,phase,fixture,version):
    assert version=='0.8.4'
    search=page.get_by_role('textbox',name='Search Games',exact=True)
    try:
        expect(search).to_be_visible()
        assert page.url.split('?',1)[0].split('/')[3]=='web'
        req=page.context.request
        cors=req.get('/web/',headers={'Origin':'https://example.invalid'})
        assert cors.ok and 'access-control-allow-origin' not in cors.headers
        if phase=='install':
            page.get_by_role('link',name='update your library',exact=True).click()
            dlg=page.get_by_role('dialog',name='Update Library')
            dlg.get_by_role('button',name='Update',exact=True).click()
            expect(dlg).to_be_hidden()
        platform=page.get_by_role('button',name=re.compile('Arcade')).first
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
        expect(page.get_by_text('Polar Drift',exact=True).filter(visible=True).first).to_be_visible()
    except Exception:
        print(phase,'search visible:',search.count()==1,'dialogs:',page.get_by_role('dialog').count())
        if page.locator('aside:visible').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,pre,code')],timeout=4000)
        raise
