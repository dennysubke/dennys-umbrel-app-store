from pathlib import Path
from playwright.sync_api import expect
import traceback

def verify(p,phase,fixture,version):
    try:
        expect(p.locator('h1.title')).to_contain_text('Miniserve')
        expect(p.locator('body')).to_contain_text(version)
        folder=p.locator('a.directory').filter(has_text='Notes')
        expect(folder).to_be_visible()
        expect(p.locator('tbody')).not_to_contain_text('shortcut')
        expect(p.locator('tbody')).to_contain_text('packing.txt')
        p.locator('#search input').fill('COAST')
        p.locator('#search button').click()
        p.wait_for_url('**/*search=COAST*')
        expect(p.locator('tbody')).not_to_contain_text('packing.txt')
        item=p.locator('tbody a').filter(has_text='coast.txt')
        expect(item).to_be_visible()
        response=p.request.get(item.evaluate('el=>el.href'))
        assert response.status==200 and response.body()==b'Tide chart'
        assert 'sandbox' in response.headers['content-security-policy']
        assert p.request.get('/shortcut').status in (400,403,404)
        p.goto('/')
        folder.click()
        expect(p.locator('h1.title')).to_contain_text('Notes')
        p.locator('th.size a').click()
        p.wait_for_url('**/*sort=size*')
        text=p.locator('tbody').inner_text()
        assert text.index('tiny.txt')<text.index('bigger.txt')
        print(phase,'read-only listing, search, byte comparison and sort verified')
    except Exception as exc:
        print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea')])
        raise AssertionError('Directory check failed') from None
