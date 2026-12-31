import re

def sign_in(p,password):
    p.goto('/#/login')
    p.get_by_placeholder('Username/Email',exact=True).fill('owner@example.org')
    p.locator('input[type=password]').fill(password)
    p.locator('button[type=submit]').click()
    p.get_by_text('All certificates',exact=True).first.wait_for(timeout=30000)

def templates(p):
    p.goto('/#/workflows/new')
    card=p.get_by_text('Monitoring template',exact=True).first
    card.wait_for()
    return card

def create(p,card):
    with p.expect_response(lambda r:r.request.method=='POST' and '/api/collections/workflow/records' in r.url) as reply:
        card.click()
    assert reply.value.ok
    p.wait_for_url(re.compile(r'#/workflows/[a-zA-Z0-9]+/design'))
    return p.url.split('/')[-2]

from pathlib import Path
import sys, traceback
from urllib.parse import urlsplit

def verify(p,phase,fixture,version):
    try:
        origin=urlsplit(p.url).netloc
        p.route('**/*',lambda route:route.continue_() if urlsplit(route.request.url).netloc==origin else route.abort())
        sign_in(p,sys.stdin.readline().strip())
        p.get_by_text('v'+version,exact=True).first.wait_for()
        marker=fixture/'draft-id'
        title='Harbour expiry alerts'
        if phase=='install':
            key=create(p,templates(p))
            p.locator('h1').filter(has_text='Untitled workflow').first.dblclick()
            field=p.get_by_placeholder('Please enter workflow name',exact=True)
            field.fill(title)
            with p.expect_response(lambda r:r.request.method=='PATCH' and '/api/collections/workflow/records/'+key in r.url) as reply:
                field.press('Enter')
            assert reply.value.ok
            marker.write_text(key)
        else:
            key=marker.read_text()
        assert re.fullmatch('[a-zA-Z0-9]+',key)
        p.goto('/#/workflows')
        p.get_by_text(title,exact=True).first.wait_for()
        p.goto('/#/workflows/'+key+'/design')
        p.locator('h1').filter(has_text=title).first.wait_for()
        p.get_by_text('Monitoring',exact=True).first.wait_for()
        p.get_by_text('Parallel',exact=True).first.wait_for()
    except Exception:
        print('Certimate lines:',[x.lineno for x in traceback.extract_tb(sys.exc_info()[2])])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,pre')],animations='disabled')
        raise AssertionError('Certimate lifecycle failed') from None
