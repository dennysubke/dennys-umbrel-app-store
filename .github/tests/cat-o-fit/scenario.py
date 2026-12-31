import sys
import hashlib
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    api=page.request
    key=sys.stdin.readline().strip()
    assert len(key)>20
    pin=str(100000+int(hashlib.sha256(key.encode()).hexdigest(),16)%900000)
    path='/api/api.php'
    try:
        assert api.get(path+'?action=ping').json()['appVersion']==version
        assert api.get('/data/.htaccess').status in (403,404)
        if phase=='install':
            page.locator('.setup-card input:focus').wait_for()
            page.get_by_placeholder('Your name',exact=True).fill('Robin')
            pins=page.locator('input[type=password]')
            for i in range(2):
                pins.nth(i).fill(pin)
            page.get_by_role('button',name='Next',exact=True).click()
            with page.expect_response(lambda r: 'area=events&action=ops' in r.url and 'demo-e1' in (r.request.post_data or ''), timeout=60000) as event:
                page.get_by_text('Start with demo data',exact=True).click()
            assert event.value.ok and event.value.json()['ok']
            user=parse_qs(urlsplit(event.value.url).query)['user'][0]
        else:
            page.locator('.member-card__name').filter(has_text='Robin').click()
            field=page.locator('.pin-input')
            page.locator('.pin-input:focus').wait_for()
            field.fill(pin)
            with page.expect_response(lambda r: path+'?action=login' in r.url) as reply:
                field.press('Enter')
            assert reply.value.ok
            user=reply.value.json()['user']
        expect(page.locator('.section-head__title').first).to_be_visible(timeout=60000)
        records=api.get(path,params={'area':'events','user':user,'action':'changes','since':'0'})
        assert records.ok and records.json()['ok'] and 'demo-e1' in records.text() and 'City Half Marathon' in records.text()
    except Exception as exc:
        print(phase,type(exc).__name__,exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,code,pre,canvas,svg')])
        raise AssertionError('Training check failed') from None
