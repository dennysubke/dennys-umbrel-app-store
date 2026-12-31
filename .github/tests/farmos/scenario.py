import sys,traceback
from pathlib import Path
import re
from playwright.sync_api import expect

def login(p,password):
    p.goto('/user/login?destination=/assets')
    p.locator('input[name=name]').fill('manager')
    p.locator('input[name=pass]').fill(password)
    p.locator('form:has(input[name=pass]) [type=submit]').first.click()
    p.wait_for_url(re.compile('/assets(?:[?].*)?$'))

def verify(p,phase,fixture,version):
    try:
        password=sys.stdin.readline().strip()
        assert password
        origin=p.evaluate('location.origin')
        p.context.route('**/*',lambda r: r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
        login(p,password)
        link=p.get_by_role('link',name='Orchard tractor',exact=True).first
        expect(link).to_be_visible(timeout=20000)
        link.click()
        p.wait_for_url(re.compile(r'/asset/[0-9]+(?:[?].*)?$'))
        assert p.evaluate('location.origin')==origin
        path=p.evaluate('location.pathname')
        marker=fixture/'asset-path'
        if phase=='install':marker.write_text(path)
        assert marker.read_text()==path
        expect(p.get_by_role('heading',name='Orchard tractor',exact=True).first).to_be_visible()
        p.goto('/asset/add/equipment')
        field=p.locator('input[name="name[0][value]"]')
        field.fill('Cider mill')
        expect(field).to_have_value('Cider mill')
    except Exception:
        print('farmOS lines:',[x.lineno for x in traceback.extract_tb(sys.exc_info()[2])])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,pre')],animations='disabled')
        raise AssertionError('farmOS lifecycle failed') from None
