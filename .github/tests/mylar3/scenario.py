from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect

def add(p,name,num):
    res=p.request.get('/add2futurewatchlist',params=dict(ComicName=name,Issue='1',Publisher='Orbit Press',ShipDate='2028-01-'+str(12+num*7),weeknumber=str(2+num),year='2028'))
    assert res.ok

def verify(page,phase,fixture,version):
    p=page
    origin=urlsplit(p.url).netloc
    p.route('**/*',lambda r:r.continue_() if urlsplit(r.request.url).netloc==origin else r.abort())
    stage='library'
    try:
        assert p.goto('/manage',wait_until='domcontentloaded').ok
        expect(p.get_by_text('Scan Comic Library',exact=True).first).to_be_visible()
        stage='watchlist'
        if phase=='install':
            add(p,'Signal Harbor',0)
            add(p,'Signal Harbor',0)
            add(p,'Jade Observatory',1)
        assert p.goto('/upcoming',wait_until='domcontentloaded').ok
        p.locator('a[href="#tabs-2"]').first.click()
        for title in ['Signal Harbor','Jade Observatory']:
            row=p.locator('tr.gradeZ').filter(has_text=title)
            expect(row).to_have_count(1)
            expect(row).to_be_visible()
            expect(row).to_contain_text('Wanted')
        if phase=='restart':
            stage='remove'
            assert p.request.get('/removeautowant',params={'comicname':'Signal Harbor','release':'2028-01-12'}).ok
            p.goto('/upcoming',wait_until='domcontentloaded')
            p.locator('a[href="#tabs-2"]').first.click()
            expect(p.get_by_text('Jade Observatory',exact=True)).to_be_visible()
            expect(p.get_by_text('Signal Harbor',exact=True)).to_have_count(0)
    except Exception:
        print(phase,stage)
        if urlsplit(p.url).path in ('/manage','/upcoming') and p.locator('a[href="#tabs-2"]').count():
            Path('diagnostics').mkdir(exist_ok=True)
            p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea')])
        raise
