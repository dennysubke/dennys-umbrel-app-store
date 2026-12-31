from pathlib import Path
import sys,io,re
from PIL import Image
from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    p=page
    secret=sys.stdin.readline().strip()
    assert len(secret)>20
    try:
        if phase=='install':
            for key,value in [('username','Rowan'),('email','rowan@example.org'),('plainPassword][first',secret),('plainPassword][second',secret)]:
                p.locator('[name="user['+key+']"]').fill(value)
            p.locator('[name="user[timezone]"]').select_option(value='Europe/Berlin',force=True)
            p.locator('form:has(input[type=password]) button[type=submit]').click()
            p.wait_for_url('**/collections')
            p.goto('/collections/add')
            p.locator('[name="collection[title]"]').fill('Travel prints')
            p.locator('button[name=submit]:visible').first.click()
            p.wait_for_url(re.compile('/collections/[^/?]+$'))
            p.goto('/items/add?collection='+p.url.split('/')[-1])
            p.locator('[name="item[name]"]').fill('North shore')
            stream=io.BytesIO()
            Image.new('RGB',(480,480),'#21576f').save(stream,format='PNG')
            p.locator('input[type=file][name="item[file]"]').set_input_files(dict(name='print.png',mimeType='image/png',buffer=stream.getvalue()))
            p.locator('[name="item[quantity]"]').fill('1')
            p.locator('form:has([name="item[name]"]) button[type=submit]:not([name=save_and_add_another]):visible').first.click()
            p.wait_for_url(re.compile('/collections/[^/?]+$'))
        else:
            p.locator('input[name=_login]').fill('Rowan')
            p.locator('input[name=_password]').fill(secret)
            p.locator('form:has(input[name=_login]) button[type=submit]').click()
            p.wait_for_url('**/collections')
        p.goto('/collections')
        p.locator('[data-title="Travel prints"] a.collection-circle-thumbnail').click()
        thumb=p.locator('[data-title="North shore"] img').first
        thumb.scroll_into_view_if_needed()
        assert thumb.evaluate('async el=>{await el.decode();return el.naturalWidth>0 && !el.src.includes("default.png")}')
        p.locator('[data-title="North shore"] a').first.click()
        p.wait_for_url('**/items/*')
        expect(p.locator('h1')).to_contain_text('North shore')
    except Exception as exc:
        print(phase,type(exc).__name__,exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea')])
        raise AssertionError('Koillection catalog flow failed') from None
