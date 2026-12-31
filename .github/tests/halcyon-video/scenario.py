from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect


def explore(page):
    page.set_default_timeout(90000)
    page.set_viewport_size({'width':900,'height':510})
    page.goto('/?demo=1',wait_until='domcontentloaded')
    page.locator('#store-loading-label').wait_for(state='hidden',timeout=270000)
    page.wait_for_function("localStorage.getItem('halcyon_first_visit') === '1'",timeout=120000)
    expect(page.locator('body')).to_contain_text('Looking over the whole store',timeout=90000)
    page.keyboard.press('p')
    page.locator('#btn-settings').wait_for()
    page.locator('#btn-settings').click()
    expect(page.locator('#settings-drawer-overlay .settings-title')).to_be_visible(timeout=60000)
    page.keyboard.press('Escape')
    expect(page.locator('#settings-drawer-overlay .settings-title')).to_be_hidden(timeout=60000)


def verify(page,phase,fixture,version):
    origin=urlsplit(page.url).netloc
    page.route('**/*',lambda r:r.continue_() if urlsplit(r.request.url).netloc==origin else r.abort())
    assert page.request.get('/__remote/status').status==403
    assert page.request.get('/__feedback').status==403
    try:
        explore(page)
        assert page.evaluate("localStorage.getItem('halcyon_first_visit')")=='1'
    except Exception:
        if urlsplit(page.url).query=='demo=1':
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea')],timeout=15000)
            print(phase,'loading visible',page.locator('#store-loading-label').is_visible())
        raise
